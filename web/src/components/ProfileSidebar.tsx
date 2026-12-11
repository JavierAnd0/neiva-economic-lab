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
  label: string;
  caption: string;
  sexo: SexoOption;
  edad: EdadOption;
  edu: EduOption;
  jefe: JefeOption;
}

const NEIVA_PRESETS: ProfilePreset[] = [
  {
    id: "joven-tecnica",
    label: "Joven técnica",
    caption: "Mujer · 15-24 · Técnica",
    sexo: "Mujer",
    edad: "15-24",
    edu: "Técnica/Tecnológica",
    jefe: "No jefe",
  },
  {
    id: "profesional-joven",
    label: "Profesional joven",
    caption: "Mujer · 25-34 · Univ.",
    sexo: "Mujer",
    edad: "25-34",
    edu: "Universitaria/Posgrado",
    jefe: "No jefe",
  },
  {
    id: "jefe-basica",
    label: "Jefe sin bachillerato",
    caption: "Hombre · 35-54 · Básica",
    sexo: "Hombre",
    edad: "35-54",
    edu: "Básica o menos",
    jefe: "Jefe",
  },
  {
    id: "joven-bachiller",
    label: "Joven bachiller",
    caption: "Hombre · 15-24 · Media",
    sexo: "Hombre",
    edad: "15-24",
    edu: "Media",
    jefe: "No jefe",
  },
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
          Casos reales de Neiva (1 clic)
        </span>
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
                <strong>{preset.label}</strong>
                <span>{preset.caption}</span>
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
            aria-checked="false"
            aria-disabled="true"
            aria-labelledby="lbl-palanca"
            aria-describedby="desc-palanca"
            disabled
            className="switch-disabled"
            title="Variable no medida por la GEIH del DANE"
          >
            <span className="switch-knob" />
          </button>
        </div>
        <p id="desc-palanca" className="satire-caption">
          Variable no medida por la GEIH del DANE (invalida el modelo).
        </p>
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
