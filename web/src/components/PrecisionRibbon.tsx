import { useState } from "react";
import { AlertTriangle, Check, CheckCircle2, Download, Info, Link2 } from "lucide-react";
import { OraculoMetadata, ProfileRecord, ViewMode } from "../types";
import { downloadShareCardPng } from "../utils/exportShareCard";

interface PrecisionRibbonProps {
  profile: ProfileRecord;
  oppositeSexProfile: ProfileRecord | undefined;
  metadata: OraculoMetadata;
  viewMode: ViewMode;
}

export function getPrecisionAssessment(profile: ProfileRecord, metadata: OraculoMetadata) {
  const tdWidthPp = (profile.td_ci_high - profile.td_ci_low) * 100;
  const p50RelWidthPct =
    ((profile.ing_p50_ci_high - profile.ing_p50_ci_low) / profile.ing_p50) * 100;
  const { td_ci_width_pp, td_cve_pct, ing_p50_rel_width_pct } = metadata.precision_thresholds;

  const reasons: string[] = [];
  if (tdWidthPp >= td_ci_width_pp) {
    reasons.push(`IC TD de ${tdWidthPp.toFixed(1)} pp (≥ ${td_ci_width_pp} pp)`);
  }
  if (profile.td_cve_pct >= td_cve_pct) {
    reasons.push(`CVE TD de ${profile.td_cve_pct.toFixed(1)}% (≥ ${td_cve_pct}%)`);
  }
  if (p50RelWidthPct >= ing_p50_rel_width_pct) {
    reasons.push(`IC salarial p50 de ${p50RelWidthPct.toFixed(1)}% (≥ ${ing_p50_rel_width_pct}%)`);
  }

  return {
    isWide: reasons.length > 0,
    tdWidthPp,
    p50RelWidthPct,
    reasons,
  };
}

export function PrecisionRibbon({
  profile,
  oppositeSexProfile,
  metadata,
  viewMode,
}: PrecisionRibbonProps) {
  const [copied, setCopied] = useState(false);
  const [downloading, setDownloading] = useState(false);
  const [downloaded, setDownloaded] = useState(false);
  const precision = getPrecisionAssessment(profile, metadata);
  const isTech = viewMode === "tecnica";

  const handleDownloadCard = async () => {
    if (downloading) return;
    setDownloading(true);
    try {
      await downloadShareCardPng(profile, oppositeSexProfile, metadata);
      setDownloaded(true);
      window.setTimeout(() => setDownloaded(false), 2600);
    } finally {
      setDownloading(false);
    }
  };

  const handleCopyLink = async () => {
    const url = window.location.href;
    try {
      if (navigator.clipboard && navigator.clipboard.writeText) {
        await navigator.clipboard.writeText(url);
      } else {
        const tmp = document.createElement("textarea");
        tmp.value = url;
        tmp.style.position = "fixed";
        tmp.style.opacity = "0";
        document.body.appendChild(tmp);
        tmp.select();
        document.execCommand("copy");
        document.body.removeChild(tmp);
      }
      setCopied(true);
      window.setTimeout(() => setCopied(false), 2500);
    } catch {
      setCopied(false);
    }
  };

  return (
    <section className="precision-ribbon" aria-label="Resumen del perfil y alertas de precisión">
      <div className="ribbon-top">
        <h1 className="profile-summary-title">
          {profile.sexo} · {profile.grupo_edad} años · {profile.nivel_edu} ·{" "}
          {profile.jefe_hogar === "Jefe" ? "Jefe(a) de hogar" : "No jefe(a)"}
        </h1>
        <div className="badges-row">
          {precision.isWide ? (
            <span
              className="badge badge-alert"
              title={`Umbral superado: ${precision.reasons.join("; ")}`}
            >
              <AlertTriangle size={14} strokeWidth={2} aria-hidden="true" />
              {isTech
                ? `IC amplio (${precision.reasons[0]})`
                : "Dato con menos encuestados: mire el rango aproximado"}
            </span>
          ) : (
            <span className="badge badge-direct">
              <CheckCircle2 size={14} strokeWidth={2} aria-hidden="true" />
              {isTech ? "Precisión dentro de umbral" : "Dato estable en la encuesta 2025"}
            </span>
          )}

          {isTech && (
            <span className="badge badge-parametric">
              <Info size={14} strokeWidth={1.9} aria-hidden="true" />
              {profile.support_flag === "directo"
                ? `Celda directa (n_eff_DSI = ${profile.support_neff_dsi.toFixed(1)})`
                : `Modelo paramétrico (n_eff_DSI = ${profile.support_neff_dsi.toFixed(1)})`}
            </span>
          )}

          <button
            type="button"
            className={`btn-share ${copied ? "copied" : ""}`}
            onClick={handleCopyLink}
            aria-live="polite"
          >
            {copied ? (
              <>
                <Check size={14} strokeWidth={2.2} aria-hidden="true" />
                Enlace copiado
              </>
            ) : (
              <>
                <Link2 size={14} strokeWidth={2} aria-hidden="true" />
                Copiar enlace de este perfil
              </>
            )}
          </button>

          <button
            type="button"
            className={`btn-download-card ${downloaded ? "downloaded" : ""}`}
            onClick={handleDownloadCard}
            disabled={downloading}
            aria-live="polite"
          >
            {downloaded ? (
              <>
                <Check size={14} strokeWidth={2.2} aria-hidden="true" />
                Tarjeta PNG descargada
              </>
            ) : (
              <>
                <Download size={14} strokeWidth={2} aria-hidden="true" />
                {downloading ? "Generando PNG…" : "Descargar tarjeta para WhatsApp / IG"}
              </>
            )}
          </button>
        </div>
      </div>

      <p className="ribbon-disclaimer">
        {isTech ? (
          <>
            Promedios condicionales estructurales del mercado laboral de Neiva (GEIH DANE 2025, 12
            meses, <span className="mono">FEX_C18 / 12</span>). No predice casos individuales ni
            implica causalidad; intervalos conglomerados por vivienda (
            <span className="mono">DIRECTORIO</span>) como cota inferior de la varianza.
          </>
        ) : (
          <>
            Promedio estructural del mercado laboral en Neiva durante 2025 (encuesta oficial GEIH
            del DANE). Muestra cómo respondió el mercado a perfiles similares, no predice su caso
            individual ni afirma causas.
          </>
        )}
      </p>
    </section>
  );
}
