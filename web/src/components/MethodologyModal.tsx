import { useEffect, useRef } from "react";
import { ExternalLink, X } from "lucide-react";
import { OraculoMetadata } from "../types";

interface MethodologyModalProps {
  open: boolean;
  onClose: () => void;
  metadata: OraculoMetadata;
}

const REPO_URL = (import.meta.env.VITE_REPO_URL as string | undefined)?.trim();

export function MethodologyModal({ open, onClose, metadata }: MethodologyModalProps) {
  const closeBtnRef = useRef<HTMLButtonElement | null>(null);

  useEffect(() => {
    if (!open) return;
    closeBtnRef.current?.focus();
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") onClose();
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [open, onClose]);

  if (!open) return null;

  return (
    <div
      className="modal-backdrop"
      role="dialog"
      aria-modal="true"
      aria-labelledby="modal-methodology-title"
      onClick={(e) => {
        if (e.target === e.currentTarget) onClose();
      }}
    >
      <div className="modal-panel">
        <div className="modal-head">
          <h2 id="modal-methodology-title">Nota metodológica y código reproducible</h2>
          <button ref={closeBtnRef} type="button" className="btn-close" onClick={onClose}>
            <X size={15} strokeWidth={2} aria-hidden="true" />
            Cerrar
          </button>
        </div>

        <div className="modal-section">
          <h3>Fuente y cobertura</h3>
          <p>
            <strong>{metadata.source}</strong>. Base consolidada de 817,550 registros a nivel
            nacional (Neiva <span className="mono">AREA == &apos;41&apos;</span>: 9,702 personas en
            fuerza de trabajo, 8,816 ocupados y 7,772 viviendas únicas). Todos los estimadores
            utilizan el ponderador anual oficial <span className="mono">FEX_C18 / 12</span>.
          </p>
        </div>

        <div className="modal-section">
          <h3>Modelos econométricos y denominadores exactos</h3>
          <ul>
            <li>
              <strong>Desempleo (Neiva, Modelo 1):</strong> regresión logística ponderada (cuasi-ML)
              sobre fuerza de trabajo (<span className="mono">FT == 1</span>) con matriz de varianza
              sándwich exacta de Binder (1983) conglomerada por vivienda{" "}
              <span className="mono">(MES, DIRECTORIO)</span>. Incorpora la interacción significativa{" "}
              <em>Mujer × Técnica/Tecnológica</em> (p = 0.0128).
            </li>
            <li>
              <strong>Informalidad y contratos OPS (Neiva, Modelo 2):</strong> regresiones
              logísticas ponderadas sobre el <strong>total de ocupados</strong> (
              <span className="mono">OCI == 1</span>, n = 8,816). En particular,{" "}
              <span className="mono">ops_prob</span> mide la proporción de contratistas cuenta propia
              por honorarios (<span className="mono">P6430 == 4 &amp; P6765 == 1</span>) sobre{" "}
              <strong>todos los ocupados del perfil</strong>, no únicamente sobre independientes.
            </li>
            <li>
              <strong>Banda salarial (p25, p50, p75, Modelo 3):</strong> regresión cuantílica
              ponderada sobre <span className="mono">ln(INGLABO)</span> excluyendo trabajadores
              familiares sin remuneración (<span className="mono">P6430 == 6</span>), con
              transformación exacta <span className="mono">(exp(β) - 1) × 100</span> e intervalos al
              95% mediante bootstrap conglomerado por vivienda (B = 200).
            </li>
            <li>
              <strong>Espejo regional (<span className="mono">city_mirror</span>, Modelo 4):</strong>{" "}
              modelos pooled sobre las 6 ciudades (Neiva, Ibagué, Armenia, Popayán, Villavicencio y
              Valledupar; n = 60,341 en FT) con <strong>efectos fijos de ciudad</strong> y pendientes
              demográficas/trimestrales comunes (<strong>sin</strong> interacciones{" "}
              <span className="mono">ciudad × perfil</span>). Las diferencias entre ciudades
              representan desplazamientos condicionales paralelos en escala logit y log-salarial, y
              la fila de Neiva en el Espejo Regional usa este modelo pooled para comparabilidad
              directa.
            </li>
          </ul>
        </div>

        <div className="modal-section">
          <h3>Límites metodológicos y alertas de precisión</h3>
          <ul>
            <li>
              <strong>No causalidad:</strong> {metadata.causal_disclaimer}
            </li>
            <li>
              <strong>Varianza muestral:</strong> {metadata.variance_note}
            </li>
            <li>
              <strong>Proxy de informalidad:</strong> {metadata.informality_note}
            </li>
            <li>
              <strong>Pesos de 2025 y SMMLV 2025 vs. 2026:</strong> los ingresos laborales se
              reportan en pesos observados de 2025 (<span className="mono">SMMLV 2025: $1.423.500</span>)
              junto con su equivalente en múltiplos de SMMLV de 2025. No se indexan automáticamente
              al incremento del 23% del SMMLV de 2026 (<span className="mono">$1.750.905</span>)
              porque cerca de la mitad del empleo en Neiva es informal y no recibe ese ajuste por
              decreto.
            </li>
            <li>
              <strong>Umbral de alerta de precisión en la interfaz:</strong> se activa el aviso de
              menor precisión cuando la amplitud del IC 95% de TD es ≥{" "}
              {metadata.precision_thresholds.td_ci_width_pp} pp, el CVE de TD es ≥{" "}
              {metadata.precision_thresholds.td_cve_pct}% o la amplitud relativa del IC 95% de p50
              es ≥ {metadata.precision_thresholds.ing_p50_rel_width_pct}%.
            </li>
          </ul>
        </div>

        <div className="modal-section">
          <h3>Auditoría Choque SMMLV 2026 (Ene–Sep 2025 vs. 2026)</h3>
          <ul>
            <li>
              <strong>Ventana exacta de 9 meses consecutivos:</strong> compara{" "}
              <span className="mono">Ene–Sep 2025</span> contra{" "}
              <span className="mono">Ene–Sep 2026</span> (Q1, Q2 y Q3 completos;{" "}
              <span className="mono">600,275</span> registros nacionales en 2026 con paridad exacta
              de 77/77 columnas frente a 2025) usando <span className="mono">w_9m = FEX_C18 / 9</span>{" "}
              para eliminar sesgos estacionales.
            </li>
            <li>
              <strong>Descomposición exacta de Kitagawa:</strong> particiona el 100% de ocupados de
              Neiva en <em>Público + Educación + Salud + OPS</em> (<span className="mono">P6430 == 2</span>,{" "}
              <span className="mono">RAMA2D_R4 ∈ 84..88</span> o <span className="mono">es_ops_independiente</span>)
              frente a <em>Privado estricto no-OPS</em>, separando exactamente el cambio intra-sector
              del efecto de recomposición de pesos.
            </li>
            <li>
              <strong>Control de composición salarial (QuantReg p50):</strong> regresión cuantílica
              ponderada sobre <span className="mono">ln(INGLABO)</span> (<span className="mono">n = 4,655</span>{" "}
              independientes/patronos informales en Neiva, 2025 + 2026) con bootstrap conglomerado por
              vivienda-año <span className="mono">(ANIO, MES, DIRECTORIO)</span> (B = 200) y
              transformación exacta <span className="mono">(exp(β) - 1) × 100</span>, controlando por
              horas (<span className="mono">P6800</span> y <span className="mono">ln P6800</span>), sexo,
              edad, educación y rama CIIU. Las medianas de las 6 ciudades usan bootstrap conglomerado por{" "}
              <span className="mono">(MES, DIRECTORIO)</span> (B = 400).
            </li>
            <li>
              <strong>Potencia estadística y MDE 80%:</strong> para evitar sobreinterpretar subceldas
              con muestra reducida (como <em>Mujer × Técnica/Tecnológica</em> jóvenes 15–24), solo se
              clasifica un cambio como robusto cuando <span className="mono">p &lt; 0.05</span> y{" "}
              <span className="mono">|Δ| ≥ MDE 80%</span> (<span className="mono">2.80 × EE_diff</span>).
            </li>
          </ul>
        </div>

        <div className="modal-section">
          <h3>Reproducibilidad y código abierto</h3>
          <p>
            El ETL, el diccionario verificado, las 37 pruebas automatizadas y los scripts de
            estimación viven en el repositorio{" "}
            {REPO_URL ? (
              <a href={REPO_URL} target="_blank" rel="noopener noreferrer">
                neiva-economic-lab <ExternalLink size={12} style={{ verticalAlign: "middle" }} />
              </a>
            ) : (
              <strong>neiva-economic-lab</strong>
            )}{" "}
            (<span className="mono">src/etl/build_geih_parquet.py</span>,{" "}
            <span className="mono">src/models/train_labor_models.py</span>,{" "}
            <span className="mono">src/models/audit_smmlv_2026_deep.py</span> y{" "}
            <span className="mono">src/models/export_smmlv_2026_json.py</span>). Esta aplicación web
            es 100% estática y solo embebe agregados estadísticos precalculados (cero microdatos
            personales).
          </p>
        </div>
      </div>
    </div>
  );
}
