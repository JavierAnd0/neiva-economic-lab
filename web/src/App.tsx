import { useEffect, useMemo, useRef, useState } from "react";
import { BookOpen } from "lucide-react";
import rawPayload from "./data/oraculo_laboral_neiva_2025.json";
import rawShock2026 from "./data/choque_smmlv_2026.json";
import {
  ChoqueSmmlv2026Payload,
  EdadOption,
  EduOption,
  JefeOption,
  OraculoPayload,
  PeerCityCode,
  SexoOption,
  TabId,
  ViewMode,
} from "./types";
import { ProfileSidebar } from "./components/ProfileSidebar";
import { PrecisionRibbon } from "./components/PrecisionRibbon";
import { VerdictBanner } from "./components/VerdictBanner";
import { RealityCards } from "./components/RealityCards";
import { SmmlvShock2026View } from "./components/SmmlvShock2026View";
import { MethodologyModal } from "./components/MethodologyModal";

const payload = rawPayload as unknown as OraculoPayload;
const shock2026 = rawShock2026 as unknown as ChoqueSmmlv2026Payload;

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

  const tabParam = params.get("tab");
  const activeTab: TabId = tabParam === "smmlv2026" ? "smmlv2026" : "oraculo";

  return { sexo, edad, edu, jefe, peerCity, viewMode, activeTab };
}

export function App() {
  const initial = useMemo(() => readInitialState(), []);
  const [sexo, setSexo] = useState<SexoOption>(initial.sexo);
  const [edad, setEdad] = useState<EdadOption>(initial.edad);
  const [edu, setEdu] = useState<EduOption>(initial.edu);
  const [jefe, setJefe] = useState<JefeOption>(initial.jefe);
  const [peerCity, setPeerCity] = useState<PeerCityCode>(initial.peerCity);
  const [viewMode, setViewMode] = useState<ViewMode>(initial.viewMode);
  const [activeTab, setActiveTab] = useState<TabId>(initial.activeTab);
  const [modalOpen, setModalOpen] = useState(false);
  const modalTriggerRef = useRef<HTMLButtonElement | null>(null);

  useEffect(() => {
    const params = new URLSearchParams();
    params.set("tab", activeTab);
    if (activeTab === "oraculo") {
      params.set("sexo", sexo === "Hombre" ? "H" : "M");
      params.set("edad", edad);
      params.set("edu", EDU_TO_PARAM[edu]);
      params.set("jefe", jefe === "Jefe" ? "1" : "0");
      params.set("par", peerCity);
    }
    params.set("vista", viewMode);
    const nextUrl = `${window.location.pathname}?${params.toString()}`;
    window.history.replaceState(null, "", nextUrl);
  }, [activeTab, sexo, edad, edu, jefe, peerCity, viewMode]);

  const handleOpenSmmlv2026 = () => {
    setActiveTab("smmlv2026");
    window.scrollTo({ top: 0, behavior: "smooth" });
  };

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

  const oppositeSexProfile = useMemo(() => {
    const oppSexo: SexoOption = sexo === "Mujer" ? "Hombre" : "Mujer";
    return payload.profiles.find(
      (p) =>
        p.sexo === oppSexo &&
        p.grupo_edad === edad &&
        p.nivel_edu === edu &&
        p.jefe_hogar === jefe
    );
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

      <nav className="tabbar" aria-label="Módulos del observatorio">
        <div className="tabbar-inner" role="tablist">
          <button
            type="button"
            role="tab"
            id="tab-btn-oraculo"
            aria-selected={activeTab === "oraculo"}
            aria-controls="panel-oraculo"
            className="tabbar-btn"
            onClick={() => setActiveTab("oraculo")}
          >
            <span className="tabbar-label">Oráculo Laboral 2025</span>
            <span className="tabbar-meta">64 perfiles · 12 meses</span>
          </button>
          <button
            type="button"
            role="tab"
            id="tab-btn-smmlv2026"
            aria-selected={activeTab === "smmlv2026"}
            aria-controls="panel-smmlv2026"
            className="tabbar-btn"
            onClick={() => setActiveTab("smmlv2026")}
          >
            <span className="tabbar-label">Choque SMMLV 2026 (Ene–Sep)</span>
            <span className="tabbar-meta">Auditoría +23% · 6 ciudades</span>
          </button>
        </div>
      </nav>

      {activeTab === "oraculo" ? (
        <main className="workspace" id="panel-oraculo" role="tabpanel" aria-labelledby="tab-btn-oraculo">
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
              oppositeSexProfile={oppositeSexProfile}
              metadata={payload.metadata}
              viewMode={viewMode}
            />

            {viewMode === "ciudadana" && (
              <VerdictBanner
                profile={activeProfile}
                oppositeSexProfile={oppositeSexProfile}
                metadata={payload.metadata}
              />
            )}

            <RealityCards
              profile={activeProfile}
              peerCity={peerCity}
              metadata={payload.metadata}
              cityBenchmarks={payload.city_benchmarks}
              viewMode={viewMode}
              onOpenSmmlv2026={handleOpenSmmlv2026}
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
      ) : (
        <main
          className="shock-workspace"
          id="panel-smmlv2026"
          role="tabpanel"
          aria-labelledby="tab-btn-smmlv2026"
        >
          <SmmlvShock2026View
            data={shock2026}
            viewMode={viewMode}
            onOpenModal={(el) => handleOpenModal(el)}
          />
        </main>
      )}

      <MethodologyModal
        open={modalOpen}
        onClose={handleCloseModal}
        metadata={payload.metadata}
      />
    </>
  );
}

export default App;
