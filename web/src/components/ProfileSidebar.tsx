import { useRef, useState } from "react";
import { Check, ShieldCheck } from "lucide-react";
import {
  CITY_META,
  EdadOption,
  EduOption,
  JefeOption,
  PeerCityCode,
  ProfileRecord,
  SexoOption,
  ViewMode,
} from "../types";

export interface ProfilePreset {
  id: string;
  citizenLabel: string;
  citizenCaption: string;
  techLabel: string;
  techCaption: string;
  sexo: SexoOption;
  edad: EdadOption;
  edu: EduOption;
  jefe: JefeOption;
}

const NEIVA_PRESETS: ProfilePreset[] = [
  {
    id: "camila-21",
    citizenLabel: "Camila, 21",
    citizenCaption: "Salió del técnico con diploma en mano",
    techLabel: "Joven técnica",
    techCaption: "Mujer · 15-24 · Técnica · No jefe",
    sexo: "Mujer",
    edad: "15-24",
    edu: "Técnica/Tecnológica",
    jefe: "No jefe",
  },
  {
    id: "andres-28",
    citizenLabel: "Andrés, 28",
    citizenCaption: "Profesional esquivando la eterna OPS",
    techLabel: "Profesional joven",
    techCaption: "Hombre · 25-34 · Univ. · No jefe",
    sexo: "Hombre",
    edad: "25-34",
    edu: "Universitaria/Posgrado",
    jefe: "No jefe",
  },
  {
    id: "don-carlos-45",
    citizenLabel: "Don Carlos, 45",
    citizenCaption: "Jefe de hogar remándola sin cartón",
    techLabel: "Jefe sin bachillerato",
    techCaption: "Hombre · 35-54 · Básica · Jefe",
    sexo: "Hombre",
    edad: "35-54",
    edu: "Básica o menos",
    jefe: "Jefe",
  },
  {
    id: "sofia-22",
    citizenLabel: "Sofía, 22",
    citizenCaption: "Bachiller buscando su primer contrato",
    techLabel: "Joven bachiller",
    techCaption: "Mujer · 15-24 · Media · No jefe",
    sexo: "Mujer",
    edad: "15-24",
    edu: "Media",
    jefe: "No jefe",
  },
];

const PALANCA_MESSAGES = [
  "Trámite rechazado: el DANE no mide familiares en nómina ni padrinos políticos. Este simulador solo funciona para mortales sin palanca.",
  "Ventanilla cerrada (Error 403): la GEIH pregunta por título y horas trabajadas, pero misteriosamente omite la casilla «conocido en campaña».",
  "Solicitud devuelta sin radicado: si tuvieras palanca asegurada no estarías consultando microdatos oficiales. Vuelve a intentar en época electoral.",
];

interface ProfileSidebarProps {
  sexo: SexoOption;
  edad: EdadOption;
  edu: EduOption;
  jefe: JefeOption;
  peerCity: PeerCityCode;
  viewMode: ViewMode;
  profile: ProfileRecord;
  onSexoChange: (v: SexoOption) => void;
  onEdadChange: (v: EdadOption) => void;
  onEduChange: (v: EduOption) => void;
  onJefeChange: (v: JefeOption) => void;
  onPeerCityChange: (v: PeerCityCode) => void;
  onApplyPreset: (preset: ProfilePreset) => void;
}

const SEXOS: SexoOption[] = ["Hombre", "Mujer"];
const EDADES: EdadOption[] = ["15-24", "25-34", "35-54", "55+"];
const EDUS: EduOption[] = [
  "Básica o menos",
  "Media",
  "Técnica/Tecnológica",
  "Universitaria/Posgrado",
];
const JEFES: JefeOption[] = ["No jefe", "Jefe"];
const PEER_CODES: PeerCityCode[] = ["73", "63", "19", "50", "20"];

export function ProfileSidebar({
  sexo,
  edad,
  edu,
  jefe,
  peerCity,
  viewMode,
  profile,
  onSexoChange,
  onEdadChange,
  onEduChange,
  onJefeChange,
  onPeerCityChange,
  onApplyPreset,
}: ProfileSidebarProps) {
  const isTech = viewMode === "tecnica";
  const [palancaBouncing, setPalancaBouncing] = useState(false);
  const [palancaClicks, setPalancaClicks] = useState(0);
  const bounceTimerRef = useRef<number | null>(null);

  const handlePalancaClick = () => {
    setPalancaBouncing(true);
    setPalancaClicks((prev) => prev + 1);
    if (bounceTimerRef.current !== null) {
      window.clearTimeout(bounceTimerRef.current);
    }
    bounceTimerRef.current = window.setTimeout(() => {
      setPalancaBouncing(false);
    }, 320);
  };

  const activePalancaMsg =
    palancaClicks > 0 ? PALANCA_MESSAGES[(palancaClicks - 1) % PALANCA_MESSAGES.length] : null;

  return (
    <aside className="sidebar" aria-label="Selector de perfil estructural">
      <div className="sidebar-head">
        <h2>Perfil estructural anónimo</h2>
        <p className="privacy-note">
          <ShieldCheck size={15} strokeWidth={1.8} aria-hidden="true" />
          <span>Sin hojas de vida ni datos personales. Cuatro rasgos demográficos.</span>
        </p>
      </div>

      <div className="presets-block" role="group" aria-labelledby="lbl-presets">
        <span id="lbl-presets" className="control-label">
          {isTech ? "Casos de referencia (1 clic)" : "Historias cotidianas de Neiva (1 clic)"}
        </span>
        {!isTech && (
          <p className="preset-disclaimer">
            Casos ilustrativos construidos con perfiles reales del DANE
          </p>
        )}
        <div className="presets-grid">
          {NEIVA_PRESETS.map((preset) => {
            const isActive =
              sexo === preset.sexo &&
              edad === preset.edad &&
              edu === preset.edu &&
              jefe === preset.jefe;
            return (
              <button
                key={preset.id}
                type="button"
                className="preset-btn"
                aria-pressed={isActive}
                onClick={() => onApplyPreset(preset)}
              >
                <strong>{isTech ? preset.techLabel : preset.citizenLabel}</strong>
                <span>{isTech ? preset.techCaption : preset.citizenCaption}</span>
              </button>
            );
          })}
        </div>
      </div>

      <div className="control-group" role="group" aria-labelledby="lbl-sexo">
        <span id="lbl-sexo" className="control-label">
          {isTech ? "Sexo al nacer (P3271)" : "Sexo"}
        </span>
        <div className="seg-row cols-2">
          {SEXOS.map((opt) => (
            <button
              key={opt}
              type="button"
              className="seg-btn"
              aria-pressed={sexo === opt}
              onClick={() => onSexoChange(opt)}
            >
              {opt}
            </button>
          ))}
        </div>
      </div>

      <div className="control-group" role="group" aria-labelledby="lbl-edad">
        <span id="lbl-edad" className="control-label">
          {isTech ? "Grupo de edad (P6040)" : "Grupo de edad"}
        </span>
        <div className="seg-row cols-4">
          {EDADES.map((opt) => (
            <button
              key={opt}
              type="button"
              className="seg-btn num"
              aria-pressed={edad === opt}
              onClick={() => onEdadChange(opt)}
            >
              {opt}
            </button>
          ))}
        </div>
      </div>

      <div className="control-group" role="group" aria-labelledby="lbl-edu">
        <span id="lbl-edu" className="control-label">
          {isTech ? "Nivel educativo alcanzado (P3042)" : "Nivel educativo"}
        </span>
        <div className="edu-stack">
          {EDUS.map((opt) => (
            <button
              key={opt}
              type="button"
              className="edu-btn"
              aria-pressed={edu === opt}
              onClick={() => onEduChange(opt)}
            >
              <span>{opt}</span>
              {edu === opt && <Check size={15} strokeWidth={2.2} aria-hidden="true" />}
            </button>
          ))}
        </div>
      </div>

      <div className="control-group" role="group" aria-labelledby="lbl-jefe">
        <span id="lbl-jefe" className="control-label">
          {isTech ? "Rol en el hogar (P6050)" : "Rol en el hogar"}
        </span>
        <div className="seg-row cols-2">
          {JEFES.map((opt) => (
            <button
              key={opt}
              type="button"
              className="seg-btn"
              aria-pressed={jefe === opt}
              onClick={() => onJefeChange(opt)}
            >
              {opt === "Jefe" ? "Jefe(a) de hogar" : "No jefe(a)"}
            </button>
          ))}
        </div>
      </div>

      <div className="control-group">
        <label htmlFor="select-peer-city" className="control-label">
          Ciudad de comparación
        </label>
        <select
          id="select-peer-city"
          className="select-input"
          value={peerCity}
          onChange={(e) => onPeerCityChange(e.target.value as PeerCityCode)}
        >
          {PEER_CODES.map((code) => (
            <option key={code} value={code}>
              {CITY_META[code].name} ({CITY_META[code].dept})
            </option>
          ))}
        </select>
      </div>

      <div className="satire-block">
        <div className="satire-row">
          <span className="satire-label" id="lbl-palanca">
            ¿Tienes &ldquo;palanca&rdquo; en la Alcaldía o la Gobernación?
          </span>
          <button
            type="button"
            role="switch"
            aria-checked={palancaBouncing}
            aria-labelledby="lbl-palanca"
            aria-describedby="desc-palanca"
            className={`switch-palanca ${palancaBouncing ? "is-bouncing" : ""}`}
            onClick={handlePalancaClick}
            title="Intentar activar palanca política"
          >
            <span className="switch-knob" />
          </button>
        </div>
        <p id="desc-palanca" className="satire-caption">
          Variable no medida por la GEIH del DANE (invalida el modelo).
        </p>
        <div className="palanca-live-region" role="status" aria-live="polite">
          {activePalancaMsg && (
            <div key={palancaClicks} className="palanca-notice">
              <span className="palanca-stamp">VENTANILLA BUROCRÁTICA · RAD. #{palancaClicks}</span>
              <p style={{ margin: 0 }}>{activePalancaMsg}</p>
            </div>
          )}
        </div>
      </div>

      {isTech && (
        <div className="support-box">
          <span>Soporte muestral en celda exacta (Neiva 2025):</span>
          <div className="support-metrics">
            <span>n_FT={profile.support_n_ft}</span>
            <span>n_OCI={profile.support_n_oci}</span>
            <span>n_DSI={profile.support_n_dsi}</span>
            <span>n_eff_DSI={profile.support_neff_dsi.toFixed(1)}</span>
          </div>
        </div>
      )}
    </aside>
  );
}
