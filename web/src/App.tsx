import { useEffect, useMemo, useRef, useState } from "react";
import { BookOpen } from "lucide-react";
import rawPayload from "./data/oraculo_laboral_neiva_2025.json";
import {
  EdadOption,
  EduOption,
  JefeOption,
  OraculoPayload,
  PeerCityCode,
  SexoOption,
  ViewMode,
} from "./types";
import { ProfileSidebar } from "./components/ProfileSidebar";
import { PrecisionRibbon } from "./components/PrecisionRibbon";
import { RealityCards } from "./components/RealityCards";
import { MethodologyModal } from "./components/MethodologyModal";

const payload = rawPayload as unknown as OraculoPayload;

const EDU_FROM_PARAM: Record<string, EduOption> = {
  basica: "Básica o menos",
  media: "Media",
  tecnica: "Técnica/Tecnológica",
  univ: "Universitaria/Posgrado",
};

const EDU_TO_PARAM: Record<EduOption, string> = {
  "Básica o menos": "basica",
  Media: "media",
  "Técnica/Tecnológica": "tecnica",
  "Universitaria/Posgrado": "univ",
};

const VALID_EDADES: EdadOption[] = ["15-24", "25-34", "35-54", "55+"];
const VALID_PEERS: PeerCityCode[] = ["73", "63", "19", "50", "20"];

function readInitialState() {
  const params = new URLSearchParams(window.location.search);
  const sexoParam = params.get("sexo");
  const sexo: SexoOption = sexoParam === "H" ? "Hombre" : sexoParam === "M" ? "Mujer" : "Mujer";

  const edadParam = params.get("edad") as EdadOption | null;
  const edad: EdadOption =
    edadParam && VALID_EDADES.includes(edadParam) ? edadParam : "25-34";

  const eduParam = params.get("edu");
  const edu: EduOption =
    eduParam && EDU_FROM_PARAM[eduParam] ? EDU_FROM_PARAM[eduParam] : "Universitaria/Posgrado";

  const jefeParam = params.get("jefe");
  const jefe: JefeOption = jefeParam === "1" ? "Jefe" : "No jefe";

  const parParam = params.get("par") as PeerCityCode | null;
  const peerCity: PeerCityCode =
    parParam && VALID_PEERS.includes(parParam) ? parParam : "73";

  const vistaParam = params.get("vista");
  const viewMode: ViewMode = vistaParam === "tecnica" ? "tecnica" : "ciudadana";

  return { sexo, edad, edu, jefe, peerCity, viewMode };
}

export function App() {
  const initial = useMemo(() => readInitialState(), []);
  const [sexo, setSexo] = useState<SexoOption>(initial.sexo);
  const [edad, setEdad] = useState<EdadOption>(initial.edad);
  const [edu, setEdu] = useState<EduOption>(initial.edu);
  const [jefe, setJefe] = useState<JefeOption>(initial.jefe);
  const [peerCity, setPeerCity] = useState<PeerCityCode>(initial.peerCity);
  const [viewMode, setViewMode] = useState<ViewMode>(initial.viewMode);
  const [modalOpen, setModalOpen] = useState(false);
  const modalTriggerRef = useRef<HTMLButtonElement | null>(null);

  useEffect(() => {
    const params = new URLSearchParams();
    params.set("sexo", sexo === "Hombre" ? "H" : "M");
    params.set("edad", edad);
    params.set("edu", EDU_TO_PARAM[edu]);
    params.set("jefe", jefe === "Jefe" ? "1" : "0");
    params.set("par", peerCity);
    params.set("vista", viewMode);
    const nextUrl = `${window.location.pathname}?${params.toString()}`;
    window.history.replaceState(null, "", nextUrl);
  }, [sexo, edad, edu, jefe, peerCity, viewMode]);

  const activeProfile = useMemo(() => {
    const match = payload.profiles.find(
      (p) =>
        p.sexo === sexo &&
        p.grupo_edad === edad &&
        p.nivel_edu === edu &&
        p.jefe_hogar === jefe
    );
    return match ?? payload.profiles[0];
  }, [sexo, edad, edu, jefe]);

  const handleOpenModal = (el: HTMLButtonElement | null) => {
    modalTriggerRef.current = el;
    setModalOpen(true);
  };

  const handleCloseModal = () => {
    setModalOpen(false);
    requestAnimationFrame(() => {
      modalTriggerRef.current?.focus();
    });
  };

  return (
    <>
      <header className="masthead">
        <div className="masthead-inner">
          <div className="brand">
            <span className="brand-title">Neiva Economic Lab — Oráculo Laboral</span>
            <p className="brand-subtitle">
              Observatorio de brechas estructurales en el mercado laboral de Neiva y ciudades pares
            </p>
          </div>
          <div className="masthead-actions">
            <div className="view-switcher" role="group" aria-label="Modo de lectura">
              <button
                type="button"
                className="view-switch-btn"
                aria-pressed={viewMode === "ciudadana"}
                onClick={() => setViewMode("ciudadana")}
              >
                Vista ciudadana
              </button>
              <button
                type="button"
                className="view-switch-btn"
                aria-pressed={viewMode === "tecnica"}
                onClick={() => setViewMode("tecnica")}
              >
                Vista técnica
              </button>
            </div>
            <button
              type="button"
              className="btn-masthead"
              onClick={(e) => handleOpenModal(e.currentTarget)}
            >
              <BookOpen size={15} strokeWidth={1.8} aria-hidden="true" />
              Metodología y código
            </button>
          </div>
        </div>
      </header>

      <main className="workspace">
        <ProfileSidebar
          sexo={sexo}
          edad={edad}
          edu={edu}
          jefe={jefe}
          peerCity={peerCity}
          viewMode={viewMode}
          profile={activeProfile}
          onSexoChange={setSexo}
          onEdadChange={setEdad}
          onEduChange={setEdu}
          onJefeChange={setJefe}
          onPeerCityChange={setPeerCity}
          onApplyPreset={(preset) => {
            setSexo(preset.sexo);
            setEdad(preset.edad);
            setEdu(preset.edu);
            setJefe(preset.jefe);
          }}
        />

        <div className="canvas">
          <PrecisionRibbon
            profile={activeProfile}
            metadata={payload.metadata}
            viewMode={viewMode}
          />

          <RealityCards
            profile={activeProfile}
            peerCity={peerCity}
            metadata={payload.metadata}
            cityBenchmarks={payload.city_benchmarks}
            viewMode={viewMode}
          />

          <footer className="footer-rigor">
            <p style={{ margin: 0 }}>
              <strong>Rigor y transparencia:</strong>{" "}
              {viewMode === "ciudadana"
                ? "Estimaciones construidas con los 12 meses de la encuesta oficial GEIH 2025 del DANE. Los márgenes de error son aproximados (agrupados por vivienda) y muestran tendencias del mercado, no causas ni predicciones individuales."
                : `${payload.metadata.variance_note} ${payload.metadata.informality_note}`}
            </p>
            <div className="footer-links">
              <button
                type="button"
                className="btn-link"
                onClick={(e) => handleOpenModal(e.currentTarget)}
              >
                Abrir ficha metodológica completa
              </button>
              <span className="mono">
                neiva-economic-lab · Módulo 1 (GEIH DANE 2025)
              </span>
            </div>
          </footer>
        </div>
      </main>

      <MethodologyModal
        open={modalOpen}
        onClose={handleCloseModal}
        metadata={payload.metadata}
      />
    </>
  );
}

export default App;
