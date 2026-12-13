import { useState } from "react";
import { AlertTriangle, Check, CheckCircle2, Link2 } from "lucide-react";
import { ChoqueSmmlv2026Payload, ViewMode } from "../types";

interface SmmlvShock2026ViewProps {
  data: ChoqueSmmlv2026Payload;
  viewMode: ViewMode;
  onOpenModal: (el: HTMLButtonElement | null) => void;
}

function fmtCop(v: number): string {
  return new Intl.NumberFormat("es-CO", {
    style: "currency",
    currency: "COP",
    maximumFractionDigits: 0,
  }).format(v);
}

function fmtSignedPct(v: number, decimals = 1): string {
  const sign = v > 0 ? "+" : "";
  return `${sign}${v.toFixed(decimals)}%`;
}

function fmtSignedPp(v: number, decimals = 2): string {
  const sign = v > 0 ? "+" : "";
  return `${sign}${v.toFixed(decimals)} pp`;
}

function fmtP(p: number): string {
  if (p < 0.0001) return "<0.0001";
  return p.toFixed(4);
}

export function SmmlvShock2026View({
  data,
  viewMode,
  onOpenModal,
}: SmmlvShock2026ViewProps) {
  const isTech = viewMode === "tecnica";
  const [copied, setCopied] = useState(false);

  const nm = data.neiva_macro;
  const wf = data.wage_fracture;
  const comp = wf.informal_indep_composition;
  const kitD = data.kitagawa.decomposition_dane;
  const kitS = data.kitagawa.decomposition_ss;
  const segPriv = data.kitagawa.segments.privado_no_ops;
  const segPub = data.kitagawa.segments.publico_ops;
  const segSens = data.kitagawa.segments.privado_ampliado_sens;

  const qrMap = Object.fromEntries(comp.quantreg_p50.map((m) => [m.id, m]));
  const shiftMap = Object.fromEntries(comp.key_shifts.map((s) => [s.label, s]));
  const mtMap = Object.fromEntries(data.mujer_tecnica.map((m) => [m.id, m]));
  const mtTotal = mtMap.total;
  const mtJov = mtMap.jovenes_15_24;
  const mt25 = mtMap.no_jovenes_25_mas;

  const handleCopyLink = async () => {
    try {
      await navigator.clipboard.writeText(window.location.href);
      setCopied(true);
      setTimeout(() => setCopied(false), 2200);
    } catch {
      setCopied(false);
    }
  };

  // --- SVG 1: La fractura salarial (-32% a +34%, columna de valores fija a la derecha) ---
  const fMin = -32;
  const fMax = 34;
  const fPlotX = 166;
  const fPlotW = 402;
  const fScale = (v: number) => fPlotX + ((v - fMin) / (fMax - fMin)) * fPlotW;
  const fZeroX = fScale(0);
  const fSmmlvX = fScale(data.metadata.smmlv_pct_change);

  // --- SVG 2: Espejo 6 ciudades ---
  const sortedByIndep = [...data.peer_cities].sort(
    (a, b) => a.wage_indep_informal.dpct - b.wage_indep_informal.dpct
  );
  const sortedByLt095 = [...data.peer_cities].sort(
    (a, b) => b.inf_lt095.diff_pp - a.inf_lt095.diff_pp
  );

  // Panel 2A scale (-24% a +45%)
  const c2aMin = -24;
  const c2aMax = 45;
  const c2PlotX = 104;
  const c2PlotW = 210;
  const c2aScale = (v: number) => c2PlotX + ((v - c2aMin) / (c2aMax - c2aMin)) * c2PlotW;
  const c2aZeroX = c2aScale(0);

  // Panel 2B scale (-4 pp a +15 pp)
  const c2bMin = -4;
  const c2bMax = 15;
  const c2bScale = (v: number) => c2PlotX + ((v - c2bMin) / (c2bMax - c2bMin)) * c2PlotW;
  const c2bZeroX = c2bScale(0);

  // --- SVG 3: Barra apilada Kitagawa ---
  const kBarX = 12;
  const kBarW = 616;
  const kPrivW = (kitD.share_intra_priv_pct / 100) * kBarW;
  const kRecombW = (kitD.share_recomb_pct / 100) * kBarW;
  const kPubW = Math.max(0, kBarW - kPrivW - kRecombW);

  // --- SVG 4: Forest plot Mujer x Técnica/Tecnológica (-25 pp a +25 pp) ---
  const pMin = -25;
  const pMax = 25;
  const pPlotX = 205;
  const pPlotW = 335;
  const pScale = (v: number) => pPlotX + ((v - pMin) / (pMax - pMin)) * pPlotW;
  const pZeroX = pScale(0);

  const forestItems = [
    {
      id: "total-td",
      label: "Total · Desempleo (TD)",
      metric: mtTotal.td,
      nNote: `n_FT = ${mtTotal.n_ft_26}, n_eff DSI = ${mtTotal.neff_dsi_26.toFixed(0)}`,
    },
    {
      id: "total-inf",
      label: "Total · Informalidad",
      metric: mtTotal.inf_dane,
      nNote: `n_OCI = ${mtTotal.n_oci_26}, n_eff = ${mtTotal.neff_oci_26.toFixed(0)}`,
    },
    {
      id: "jov-td",
      label: "Jóvenes 15–24 · Desempleo",
      metric: mtJov.td,
      nNote: `n_FT = ${mtJov.n_ft_26}, n_eff DSI = ${mtJov.neff_dsi_26.toFixed(0)}`,
    },
    {
      id: "jov-inf",
      label: "Jóvenes 15–24 · Informalidad",
      metric: mtJov.inf_dane,
      nNote: `n_OCI = ${mtJov.n_oci_26}, n_eff = ${mtJov.neff_oci_26.toFixed(0)}`,
    },
  ];

  return (
    <div className="shock-canvas">
      {/* Encabezado editorial de la pestaña */}
      <section className="shock-hero">
        <div className="shock-hero-top">
          <div>
            <span className="shock-kicker">
              {isTech
                ? "AUDITORÍA EMPÍRICA · GEIH DANE ENE–SEP 2025 vs. ENE–SEP 2026 (9 MESES)"
                : "LO QUE PASÓ EN LA CALLE · ENE–SEP 2025 vs. ENE–SEP 2026 (9 MESES)"}
            </span>
            <h1 className="shock-title">
              {isTech
                ? `Choque del salario mínimo 2026 (+${data.metadata.smmlv_pct_change.toFixed(0)}%) en Neiva`
                : `El salario mínimo subió ${data.metadata.smmlv_pct_change.toFixed(0)}% en 2026: así le pegó a Neiva`}
            </h1>
            <p className="shock-lead">
              {isTech
                ? `Evaluación interanual sobre exactamente los mismos 9 meses consecutivos (Q1–Q3 completos, w_9m = FEX_C18 / 9; viviendas-mes en Neiva: ${nm.clusters_25.toLocaleString("es-CO")} en 2025 y ${nm.clusters_26.toLocaleString("es-CO")} en 2026) tras el alza del SMMLV de ${fmtCop(data.metadata.smmlv_2025)} a ${fmtCop(data.metadata.smmlv_2026)}.`
                : `Cuando el salario mínimo subió de ${fmtCop(data.metadata.smmlv_2025)} a ${fmtCop(data.metadata.smmlv_2026)}, ¿qué pasó de verdad en la calle? Comparamos los primeros 9 meses de 2026 contra los mismos 9 meses de 2025 en Neiva y 5 ciudades vecinas.`}
            </p>
          </div>
          <button type="button" className="btn-share-inline" onClick={handleCopyLink}>
            {copied ? (
              <>
                <Check size={14} strokeWidth={2.2} aria-hidden="true" />
                Enlace copiado
              </>
            ) : (
              <>
                <Link2 size={14} strokeWidth={1.9} aria-hidden="true" />
                Copiar enlace de esta auditoría
              </>
            )}
          </button>
        </div>

        {/* Franja de 4 KPIs titulares */}
        <div className="shock-kpi-grid">
          <div className="shock-kpi">
            <span className="shock-kpi-label">Desempleo en Neiva (Ene–Sep)</span>
            <span className="shock-kpi-val num">
              {nm.td.est_25.toFixed(1)}% → {nm.td.est_26.toFixed(1)}%
            </span>
            <span className="shock-kpi-sub">
              {isTech
                ? `${fmtSignedPp(nm.td.diff_pp)} (EE ${nm.td.se_diff.toFixed(2)}, p=${fmtP(nm.td.p_val)})`
                : "Sin cambio estadístico relevante"}
            </span>
          </div>
          <div className="shock-kpi">
            <span className="shock-kpi-label">
              {isTech ? "Informalidad DANE Proxy" : "Trabajo informal en Neiva"}
            </span>
            <span className="shock-kpi-val accent-formal num">
              {fmtSignedPp(nm.inf_dane.diff_pp)}
            </span>
            <span className="shock-kpi-sub">
              {isTech
                ? `${nm.inf_dane.est_25.toFixed(2)}% → ${nm.inf_dane.est_26.toFixed(2)}% (p=${fmtP(nm.inf_dane.p_val)})`
                : `Bajó de ${Math.round(nm.inf_dane.est_25)} a ${Math.round(nm.inf_dane.est_26)} de cada 100`}
            </span>
          </div>
          <div className="shock-kpi">
            <span className="shock-kpi-label">
              {isTech ? "Asalariados formales (mediana)" : "Trabajadores con contrato formal"}
            </span>
            <span className="shock-kpi-val accent-neiva num">
              {fmtSignedPct(wf.segments[0].dpct)}
            </span>
            <span className="shock-kpi-sub">
              {isTech
                ? `${fmtCop(wf.segments[0].m25)} → ${fmtCop(wf.segments[0].m26)} (traspaso ${wf.segments[0].passthrough_pct.toFixed(0)}%)`
                : "Sí recibieron el aumento completo del 23%"}
            </span>
          </div>
          <div className="shock-kpi">
            <span className="shock-kpi-label">
              {isTech ? "Informales < 0,95 SMMLV" : "Informales ganando menos del mínimo"}
            </span>
            <span className="shock-kpi-val accent-alert num">
              {fmtSignedPp(nm.inf_lt095.diff_pp)}
            </span>
            <span className="shock-kpi-sub">
              {isTech
                ? `${nm.inf_lt095.est_25.toFixed(1)}% → ${nm.inf_lt095.est_26.toFixed(1)}% (p=${fmtP(nm.inf_lt095.p_val)})`
                : `Subió de ${Math.round(nm.inf_lt095.est_25)} a ${Math.round(nm.inf_lt095.est_26)} de cada 100 informales`}
            </span>
          </div>
        </div>
      </section>

      {/* BLOQUE 1: LA FRACTURA SALARIAL */}
      <article className="sheet" aria-labelledby="shock-title-1">
        <div className="sheet-header">
          <h2 id="shock-title-1" className="sheet-title">
            {isTech
              ? "1. La fractura salarial: +23% en el papel vs. la calle"
              : "1. El mínimo subió 23% por decreto... pero en la calle no le llegó a todos"}
          </h2>
          {isTech && <span className="sheet-tag">Traspaso + QuantReg p50</span>}
        </div>

        <p className="sheet-prose">
          {isTech
            ? "Frente al incremento legal de +23,0% del SMMLV, la mediana salarial nominal de los asalariados formales en Neiva absorbió el 101% del ajuste, mientras los asalariados informales registraron traspaso parcial (+7,7%) y los independientes informales cayeron -16,7% en mediana mensual."
            : "El aumento del 23% no llegó parejo para todo el mundo en Neiva. Quienes tienen contrato formal sí vieron subir su salario en la misma proporción (+23,2%), pero entre quienes trabajan en la informalidad el ingreso se quedó muy atrás —o incluso cayó en ingresos mensuales—."}
        </p>

        <div className="viz-block">
          <svg
            className="viz-svg"
            viewBox="0 0 640 164"
            role="img"
            aria-label={`Traspaso salarial en Neiva Ene-Sep 2025 vs 2026 frente al alza legal de +23% del SMMLV: asalariados formales ${fmtSignedPct(wf.segments[0].dpct)}, asalariados informales ${fmtSignedPct(wf.segments[1].dpct)}, independientes informales ${fmtSignedPct(wf.segments[2].dpct)}.`}
          >
            <title>
              Variación nominal de la mediana salarial en Neiva por segmento frente al +23% del SMMLV
            </title>

            {/* Rejilla vertical y línea de 0% */}
            <line x1={fZeroX} y1="16" x2={fZeroX} y2="132" stroke="#b6c2bc" strokeWidth="1.4" />
            <text
              x={fZeroX}
              y="148"
              textAnchor="middle"
              fontSize="10"
              fill="#586a72"
              fontFamily="JetBrains Mono, monospace"
            >
              0%
            </text>

            {/* Línea de referencia SMMLV +23% */}
            <line
              x1={fSmmlvX}
              y1="10"
              x2={fSmmlvX}
              y2="134"
              stroke="#7e4b08"
              strokeWidth="1.6"
              strokeDasharray="4 3"
            />
            <text
              x={fSmmlvX}
              y="150"
              textAnchor="middle"
              fontSize="10.5"
              fontWeight="600"
              fill="#7e4b08"
              fontFamily="JetBrains Mono, monospace"
            >
              SMMLV +23,0%
            </text>

            {wf.segments.map((seg, idx) => {
              const y = 26 + idx * 38;
              const valX = fScale(seg.dpct);
              const barX = Math.min(fZeroX, valX);
              const barW = Math.max(2, Math.abs(valX - fZeroX));
              const fill =
                seg.id === "asalariados_formales"
                  ? "#1d664e"
                  : seg.id === "asalariados_informales"
                    ? "#64757d"
                    : "#9a3219";
              const ciLowX = fScale(Math.max(fMin, seg.dpct - 1.96 * seg.se_dpct));
              const ciHighX = fScale(Math.min(fMax, seg.dpct + 1.96 * seg.se_dpct));

              return (
                <g key={seg.id}>
                  <text
                    x="0"
                    y={y + 13}
                    fontSize="12"
                    fontWeight="600"
                    fill="#111c21"
                    fontFamily="Public Sans, sans-serif"
                  >
                    {seg.label}
                  </text>
                  <rect x={barX} y={y} width={barW} height="18" rx="3" fill={fill} />
                  {isTech && seg.se_dpct > 0 && (
                    <>
                      <line
                        x1={ciLowX}
                        y1={y + 9}
                        x2={ciHighX}
                        y2={y + 9}
                        stroke="#111c21"
                        strokeWidth="1.6"
                      />
                      <line x1={ciLowX} y1={y + 5} x2={ciLowX} y2={y + 13} stroke="#111c21" strokeWidth="1.4" />
                      <line x1={ciHighX} y1={y + 5} x2={ciHighX} y2={y + 13} stroke="#111c21" strokeWidth="1.4" />
                    </>
                  )}
                  <text
                    x="638"
                    y={y + 13}
                    textAnchor="end"
                    fontSize="11.5"
                    fontWeight="700"
                    fill={fill}
                    fontFamily="JetBrains Mono, monospace"
                  >
                    {fmtSignedPct(seg.dpct)}
                  </text>
                </g>
              );
            })}
          </svg>
        </div>

        {/* Explicación de composición en independientes informales */}
        <div className="callout-neutral">
          <h4>
            {isTech
              ? "Control de composición en independientes informales (Control 2): por qué -16,7% mensual ≠ -16,7% por hora"
              : "¿Por qué cayeron -16,7% los ingresos mensuales de independientes informales?"}
          </h4>
          <p style={{ margin: "0 0 0.65rem" }}>
            {isTech ? (
              <>
                Al dividir por horas trabajadas (<span className="mono">INGLABO / (P6800 × 4,33)</span>),
                la mediana por hora cayó solo{" "}
                <strong className="num">{fmtSignedPct(comp.hourly_all.dpct_p50)}</strong> (
                {fmtCop(comp.hourly_all.y25.p50)} → {fmtCop(comp.hourly_all.y26.p50)}/h,{" "}
                <span className="mono">p = {fmtP(comp.hourly_all.p_val)}</span>). La brecha mensual
                responde a recomposición del grupo: jornadas cortas{" "}
                <span className="mono">&lt; 20 h/sem</span>{" "}
                (<strong className="num">{fmtSignedPp(comp.hours_p6800.lt_20h.diff_pp)}</strong>,{" "}
                <span className="mono">p = {fmtP(comp.hours_p6800.lt_20h.p_val)}</span>), mayores{" "}
                <strong>55+</strong> (
                <strong className="num">
                  {fmtSignedPp(shiftMap["Mayores 55+"].diff_pp)}
                </strong>
                , <span className="mono">p = {fmtP(shiftMap["Mayores 55+"].p_val)}</span>) y menor
                peso de <strong>Construcción</strong> (
                <strong className="num">
                  {fmtSignedPp(shiftMap["Rama: Construcción"].diff_pp)}
                </strong>
                , <span className="mono">p = {fmtP(shiftMap["Rama: Construcción"].p_val)}</span>).
              </>
            ) : (
              <>
                No significa que cada hora trabajada se haya desplomado un 17%: el{" "}
                <strong>pago mediano por hora</strong> de quienes trabajan por cuenta propia informal
                quedó en <strong>{fmtCop(comp.hourly_all.y26.p50)}/hora</strong> (apenas{" "}
                <strong className="num">{fmtSignedPct(comp.hourly_all.dpct_p50)}</strong> frente a{" "}
                {fmtCop(comp.hourly_all.y25.p50)} en 2025). La caída mensual más fuerte ocurrió porque
                en 2026 cambió <em>quiénes y cuántas horas</em> trabajan en el rebusque: subieron las
                jornadas cortas de menos de 20 horas semanales (
                <strong className="num">{fmtSignedPp(comp.hours_p6800.lt_20h.diff_pp)}</strong>),
                creció el peso de mayores de 55 años (
                <strong className="num">{fmtSignedPp(shiftMap["Mayores 55+"].diff_pp)}</strong>) y
                cayó el empleo en Construcción (
                <strong className="num">
                  {fmtSignedPp(shiftMap["Rama: Construcción"].diff_pp)}
                </strong>
                ).
              </>
            )}
          </p>

          {isTech && (
            <div className="tech-table-wrap">
              <table className="tech-table">
                <thead>
                  <tr>
                    <th>Regresión cuantílica (p50) sobre ln(INGLABO)</th>
                    <th className="num">β (anio_2026)</th>
                    <th className="num">Efecto exacto</th>
                    <th className="num">IC 95%</th>
                    <th className="num">p-valor</th>
                    <th className="num">Pseudo-R1</th>
                  </tr>
                </thead>
                <tbody>
                  {comp.quantreg_p50.map((m) => (
                    <tr key={m.id} className={m.id === "M2" || m.id === "M2b" ? "row-highlight" : ""}>
                      <td>{m.label}</td>
                      <td className="mono num">{m.beta.toFixed(4)}</td>
                      <td className="mono num">
                        <strong>{fmtSignedPct(m.pct_effect)}</strong>
                      </td>
                      <td className="mono num">
                        [{fmtSignedPct(m.pct_ci_low)}, {fmtSignedPct(m.pct_ci_high)}]
                      </td>
                      <td className="mono num">{fmtP(m.p_val)}</td>
                      <td className="mono num">{m.pseudo_r1.toFixed(4)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
              <p className="table-footnote">
                Muestra agrupada 2025 + 2026 (<span className="mono">INGLABO &gt; 0</span> y{" "}
                <span className="mono">P6800 &gt; 0</span>):{" "}
                <span className="mono">n = {qrMap.M0.n_obs.toLocaleString("es-CO")}</span>,{" "}
                <span className="mono">{qrMap.M0.n_clusters.toLocaleString("es-CO")}</span>{" "}
                viviendas-año conglomeradas, bootstrap <span className="mono">B = 200</span>.
              </p>
            </div>
          )}
        </div>
      </article>

      {/* BLOQUE 2: NEIVA, EL ÚNICO OUTLIER ENTRE 6 CIUDADES */}
      <article className="sheet" aria-labelledby="shock-title-2">
        <div className="sheet-header">
          <h2 id="shock-title-2" className="sheet-title">
            {isTech
              ? "2. Neiva, el único outlier entre 6 ciudades intermedias"
              : "2. Neiva, la única de 6 ciudades donde el rebusque perdió terreno"}
          </h2>
          {isTech && <span className="sheet-tag">Control 3 · 6 ciudades</span>}
        </div>

        <p className="sheet-prose">
          {isTech
            ? "Mientras el traspaso en asalariados formales fue generalizado en las 6 ciudades (+17,6% a +33,3%), Neiva fue la única ciudad con caída nominal significativa en independientes informales (-16,7%, p = 0.0116) y un salto de +12,29 pp (p < 0.0001) en informales por debajo de 0,95 SMMLV."
            : "Al comparar a Neiva con Ibagué, Armenia, Popayán, Villavicencio y Valledupar, la diferencia salta a la vista: en las otras 5 ciudades los ingresos mensuales de independientes informales subieron entre +11% y +39%, mientras Neiva fue la única donde retrocedieron y donde más creció la gente informal ganando por debajo del mínimo."}
        </p>

        <div className="shock-grid-2">
          {/* Panel 2A */}
          <div className="subpanel">
            <h3 className="subpanel-title">
              {isTech
                ? "Independientes informales: cambio en mediana nominal (25 → 26)"
                : "Cuenta propia informal: cambio en ingreso mensual (25 → 26)"}
            </h3>
            <svg
              className="viz-svg"
              viewBox="0 0 380 218"
              role="img"
              aria-label={`Cambio porcentual en la mediana salarial de independientes informales entre Ene-Sep 2025 y 2026: Neiva ${fmtSignedPct(data.peer_cities[0].wage_indep_informal.dpct)} (única ciudad negativa), frente a las 5 ciudades pares entre +11.1% y +38.9%.`}
            >
              <title>Variación nominal de independientes informales en 6 ciudades</title>
              <line x1={c2aZeroX} y1="10" x2={c2aZeroX} y2="196" stroke="#b6c2bc" strokeWidth="1.3" />
              <text
                x={c2aZeroX}
                y="211"
                textAnchor="middle"
                fontSize="9.5"
                fill="#586a72"
                fontFamily="JetBrains Mono, monospace"
              >
                0%
              </text>
              {sortedByIndep.map((c, idx) => {
                const y = 18 + idx * 30;
                const v = c.wage_indep_informal.dpct;
                const xVal = c2aScale(v);
                const xBar = Math.min(c2aZeroX, xVal);
                const wBar = Math.max(2, Math.abs(xVal - c2aZeroX));
                const fill = c.is_neiva ? "#9a3219" : "#195872";
                const lblX = v >= 0 ? xVal + 5 : xVal - 5;
                return (
                  <g key={c.area}>
                    <text
                      x="0"
                      y={y + 12}
                      fontSize="11.5"
                      fontWeight={c.is_neiva ? "700" : "500"}
                      fill={c.is_neiva ? "#9a3219" : "#3c4d55"}
                      fontFamily="Public Sans, sans-serif"
                    >
                      {c.name}
                    </text>
                    <rect x={xBar} y={y} width={wBar} height="16" rx="2.5" fill={fill} opacity={c.is_neiva ? 1 : 0.78} />
                    <text
                      x={lblX}
                      y={y + 12}
                      textAnchor={v >= 0 ? "start" : "end"}
                      fontSize="10.5"
                      fontWeight={c.is_neiva ? "700" : "600"}
                      fill={c.is_neiva ? "#9a3219" : "#111c21"}
                      fontFamily="JetBrains Mono, monospace"
                    >
                      {fmtSignedPct(v)}
                    </text>
                  </g>
                );
              })}
            </svg>
          </div>

          {/* Panel 2B */}
          <div className="subpanel">
            <h3 className="subpanel-title">
              {isTech
                ? "Informales ganando < 0,95 SMMLV: cambio en puntos porcentuales"
                : "Informales ganando menos del mínimo: cuánto aumentó (en puntos)"}
            </h3>
            <svg
              className="viz-svg"
              viewBox="0 0 380 218"
              role="img"
              aria-label={`Cambio en puntos porcentuales de trabajadores informales ganando menos de 0,95 SMMLV: Neiva ${fmtSignedPp(data.peer_cities[0].inf_lt095.diff_pp)}, muy por encima de Armenia (+3.44 pp), Ibagué (+2.25 pp), Villavicencio (+1.52 pp), Valledupar (-0.34 pp) y Popayán (-1.21 pp).`}
            >
              <title>Cambio en proporción de informales por debajo de 0,95 SMMLV en 6 ciudades</title>
              <line x1={c2bZeroX} y1="10" x2={c2bZeroX} y2="196" stroke="#b6c2bc" strokeWidth="1.3" />
              <text
                x={c2bZeroX}
                y="211"
                textAnchor="middle"
                fontSize="9.5"
                fill="#586a72"
                fontFamily="JetBrains Mono, monospace"
              >
                0 pp
              </text>
              {sortedByLt095.map((c, idx) => {
                const y = 18 + idx * 30;
                const v = c.inf_lt095.diff_pp;
                const xVal = c2bScale(v);
                const xBar = Math.min(c2bZeroX, xVal);
                const wBar = Math.max(2, Math.abs(xVal - c2bZeroX));
                const fill = c.is_neiva ? "#9a3219" : v > 0 ? "#b07319" : "#1d664e";
                const lblX = v >= 0 ? xVal + 5 : xVal - 5;
                return (
                  <g key={c.area}>
                    <text
                      x="0"
                      y={y + 12}
                      fontSize="11.5"
                      fontWeight={c.is_neiva ? "700" : "500"}
                      fill={c.is_neiva ? "#9a3219" : "#3c4d55"}
                      fontFamily="Public Sans, sans-serif"
                    >
                      {c.name}
                    </text>
                    <rect x={xBar} y={y} width={wBar} height="16" rx="2.5" fill={fill} opacity={c.is_neiva ? 1 : 0.78} />
                    <text
                      x={lblX}
                      y={y + 12}
                      textAnchor={v >= 0 ? "start" : "end"}
                      fontSize="10.5"
                      fontWeight={c.is_neiva ? "700" : "600"}
                      fill={c.is_neiva ? "#9a3219" : "#111c21"}
                      fontFamily="JetBrains Mono, monospace"
                    >
                      {fmtSignedPp(v)}
                    </text>
                  </g>
                );
              })}
            </svg>
          </div>
        </div>

        {isTech && (
          <div className="tech-table-wrap" style={{ marginTop: "0.9rem" }}>
            <table className="tech-table">
              <thead>
                <tr>
                  <th>Ciudad (Ene–Sep 25 → 26)</th>
                  <th className="num">Δ TD (p)</th>
                  <th className="num">Δ Inf DANE (p)</th>
                  <th className="num">Δ OPS (p)</th>
                  <th className="num">Asal. Formal</th>
                  <th className="num">Asal. Informal</th>
                  <th className="num">Indep. Informal</th>
                  <th className="num">Inf &lt;0,95 SMMLV</th>
                </tr>
              </thead>
              <tbody>
                {data.peer_cities.map((c) => (
                  <tr key={c.area} className={c.is_neiva ? "row-highlight" : ""}>
                    <td>
                      <strong>{c.name}</strong>
                    </td>
                    <td className="mono num">
                      {fmtSignedPp(c.td.diff_pp)} ({fmtP(c.td.p_val)})
                    </td>
                    <td className="mono num">
                      {fmtSignedPp(c.inf_dane.diff_pp)} ({fmtP(c.inf_dane.p_val)})
                    </td>
                    <td className="mono num">
                      {fmtSignedPp(c.ops.diff_pp)} ({fmtP(c.ops.p_val)})
                    </td>
                    <td className="mono num">{fmtSignedPct(c.wage_asal_formal.dpct)}</td>
                    <td className="mono num">{fmtSignedPct(c.wage_asal_informal.dpct)}</td>
                    <td className="mono num">
                      <strong className={c.is_neiva ? "accent-alert" : ""}>
                        {fmtSignedPct(c.wage_indep_informal.dpct)}
                      </strong>
                    </td>
                    <td className="mono num">
                      <strong className={c.is_neiva ? "accent-alert" : ""}>
                        {fmtSignedPp(c.inf_lt095.diff_pp)}
                      </strong>{" "}
                      ({fmtP(c.inf_lt095.p_val)})
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </article>

      {/* BLOQUE 3: DESCOMPOSICIÓN KITAGAWA */}
      <article className="sheet" aria-labelledby="shock-title-3">
        <div className="sheet-header">
          <h2 id="shock-title-3" className="sheet-title">
            {isTech
              ? "3. ¿Se formalizó Neiva o creció el Estado? (Descomposición Kitagawa)"
              : "3. ¿Se formalizó Neiva o creció el empleo público y las OPS?"}
          </h2>
          {isTech && <span className="sheet-tag">Control 1 · Kitagawa</span>}
        </div>

        <p className="sheet-prose">
          {isTech
            ? `La caída de ${fmtSignedPp(kitD.total_diff_pp)} en informalidad DANE Proxy en Neiva se descompone exactamente en tres fuerzas: ${kitD.share_intra_priv_pct.toFixed(1)}% (${fmtSignedPp(kitD.intra_priv_pp)}) por formalización intra-sector privado no-OPS, ${kitD.share_recomb_pct.toFixed(1)}% (${fmtSignedPp(kitD.recomb_pp)}) por recomposición hacia empleo público/educación/salud/OPS, y ${kitD.share_intra_pub_pct.toFixed(1)}% (${fmtSignedPp(kitD.intra_pub_pp)}) dentro de ese bloque.`
            : `La informalidad en Neiva bajó ${Math.abs(kitD.total_diff_pp).toFixed(2)} puntos en 2026. Para saber si eso fue empleo privado de verdad o solo contratos del Estado y OPS, partimos la mejora en tres piezas: más de la mitad (${kitD.share_intra_priv_pct.toFixed(1)}%) sí ocurrió dentro de empresas privadas sin OPS, mientras cerca de un tercio (${kitD.share_recomb_pct.toFixed(1)}%) llegó por el crecimiento de empleo público, educación, salud y OPS.`}
        </p>

        <div className="viz-block">
          <svg
            className="viz-svg"
            viewBox="0 0 640 104"
            role="img"
            aria-label={`Descomposición exacta de Kitagawa de la caída de ${fmtSignedPp(kitD.total_diff_pp)} en informalidad en Neiva: ${kitD.share_intra_priv_pct.toFixed(1)}% (${fmtSignedPp(kitD.intra_priv_pp)}) formalización privada no-OPS, ${kitD.share_recomb_pct.toFixed(1)}% (${fmtSignedPp(kitD.recomb_pp)}) recomposición hacia público/educación/salud/OPS, y ${kitD.share_intra_pub_pct.toFixed(1)}% (${fmtSignedPp(kitD.intra_pub_pp)}) intra-público/OPS.`}
          >
            <title>
              Descomposición Kitagawa de la caída de informalidad en Neiva ({fmtSignedPp(kitD.total_diff_pp)})
            </title>

            {/* Barra 100% apilada */}
            <rect x={kBarX} y="14" width={kPrivW} height="34" rx="3" fill="#1d664e" />
            <rect x={kBarX + kPrivW} y="14" width={kRecombW} height="34" fill="#b07319" />
            <rect
              x={kBarX + kPrivW + kRecombW}
              y="14"
              width={kPubW}
              height="34"
              rx="3"
              fill="#195872"
            />

            {/* Etiquetas dentro de cada segmento */}
            <text
              x={kBarX + kPrivW / 2}
              y="35"
              textAnchor="middle"
              fontSize="12"
              fontWeight="700"
              fill="#ffffff"
              fontFamily="JetBrains Mono, monospace"
            >
              {kitD.share_intra_priv_pct.toFixed(1)}% ({fmtSignedPp(kitD.intra_priv_pp)})
            </text>
            <text
              x={kBarX + kPrivW + kRecombW / 2}
              y="35"
              textAnchor="middle"
              fontSize="12"
              fontWeight="700"
              fill="#ffffff"
              fontFamily="JetBrains Mono, monospace"
            >
              {kitD.share_recomb_pct.toFixed(1)}% ({fmtSignedPp(kitD.recomb_pp)})
            </text>
            <text
              x={kBarX + kPrivW + kRecombW + kPubW / 2}
              y="35"
              textAnchor="middle"
              fontSize="11"
              fontWeight="700"
              fill="#ffffff"
              fontFamily="JetBrains Mono, monospace"
            >
              {kitD.share_intra_pub_pct.toFixed(1)}%
            </text>

            {/* Leyenda inferior */}
            <rect x="12" y="64" width="11" height="11" rx="2" fill="#1d664e" />
            <text x="28" y="74" fontSize="11" fill="#111c21" fontFamily="Public Sans, sans-serif">
              Formalización privada no-OPS
            </text>

            <rect x="216" y="64" width="11" height="11" rx="2" fill="#b07319" />
            <text x="232" y="74" fontSize="11" fill="#111c21" fontFamily="Public Sans, sans-serif">
              {isTech ? "Recomposición hacia Público/Educ/Salud/OPS" : "Más empleo público, educación, salud y OPS"}
            </text>

            <rect x="498" y="64" width="11" height="11" rx="2" fill="#195872" />
            <text x="514" y="74" fontSize="11" fill="#111c21" fontFamily="Public Sans, sans-serif">
              {isTech ? "Intra-público/OPS" : "Mejora interna estatal"}
            </text>

            <text
              x="12"
              y="95"
              fontSize="10.5"
              fill="#586a72"
              fontFamily="JetBrains Mono, monospace"
            >
              {isTech
                ? `Suma exacta Kitagawa: ${fmtSignedPp(kitD.intra_priv_pp)} + ${fmtSignedPp(kitD.recomb_pp)} + ${fmtSignedPp(kitD.intra_pub_pp)} = ${fmtSignedPp(kitD.sum_check_pp)}`
                : `Total mejora en informalidad: ${fmtSignedPp(kitD.sum_check_pp)} (privado + sector público y OPS)`}
            </text>
          </svg>
        </div>

        <div className="sub-ledger">
          <div className="ledger-item">
            <span className="ledger-label">Sector estrictamente privado no-OPS</span>
            <span className="ledger-value accent-formal">
              {fmtSignedPp(segPriv.inf_dane.diff_pp)} en informalidad
            </span>
            <span className="ledger-sub">
              {segPriv.inf_dane.est_25.toFixed(1)}% → {segPriv.inf_dane.est_26.toFixed(1)}% (
              {isTech
                ? `EE ${segPriv.inf_dane.se_diff.toFixed(2)}, p=${fmtP(segPriv.inf_dane.p_val)}`
                : "baja estadísticamente confirmada"}
              ) · Empleo {fmtSignedPct(segPriv.oci_dpct)}
            </span>
          </div>
          <div className="ledger-item">
            <span className="ledger-label">Público + Educación + Salud + OPS</span>
            <span className="ledger-value accent-neiva">
              {fmtSignedPct(segPub.oci_dpct)} en ocupados
            </span>
            <span className="ledger-sub">
              Su peso en Neiva pasó de {segPub.share_25.toFixed(1)}% a {segPub.share_26.toFixed(1)}% (
              {fmtSignedPp(segPub.share_dpp)}) · Informalidad {segPub.inf_dane.est_25.toFixed(1)}% →{" "}
              {segPub.inf_dane.est_26.toFixed(1)}%
            </span>
          </div>
        </div>

        {isTech && (
          <p className="table-footnote" style={{ marginTop: "0.75rem" }}>
            <strong>Verificación de sensibilidad:</strong> en Seguridad Social (
            <span className="mono">Inf SS</span>, {fmtSignedPp(kitS.total_diff_pp)}), el efecto
            intra-privado explica <strong>{kitS.share_intra_priv_pct.toFixed(1)}%</strong> (
            {fmtSignedPp(kitS.intra_priv_pp)}) y la recomposición{" "}
            <strong>{kitS.share_recomb_pct.toFixed(1)}%</strong> ({fmtSignedPp(kitS.recomb_pp)}). Al
            excluir únicamente <span className="mono">P6430 == 2 | OPS</span> (dejando salud y
            educación privada dentro del sector privado), la informalidad privada cae{" "}
            <strong>{fmtSignedPp(segSens.inf_dane.diff_pp)}</strong> (
            <span className="mono">p = {fmtP(segSens.inf_dane.p_val)}</span>).
          </p>
        )}
      </article>

      {/* BLOQUE 4: LUPA DE RIGOR (MUJER x TÉCNICA/TECNOLÓGICA) */}
      <article className="sheet" aria-labelledby="shock-title-4">
        <div className="sheet-header">
          <h2 id="shock-title-4" className="sheet-title">
            {isTech
              ? "4. Lupa de rigor: Mujer × Técnica/Tecnológica (qué es real y qué no tiene potencia)"
              : "4. Ojo con celebrar antes de tiempo (Mujeres con título técnico)"}
          </h2>
          {isTech && <span className="sheet-tag">Control 4 · Potencia y MDE 80%</span>}
        </div>

        <p className="sheet-prose">
          {isTech
            ? "Auditoría de potencia estadística con errores estándar conglomerados por vivienda y MDE al 80% (α = 0.05). Solo se marca como hallazgo robusto cuando p < 0.05 y |Δ| ≥ MDE 80%. La caída de TD en el total de mujeres técnicas es sólida, pero el repunte en informalidad y toda la subcelda 15–24 carecen de potencia."
            : "En 2025 vimos que las mujeres con título técnico o tecnológico sufrían uno de los desempleos más duros de Neiva. En 2026 esa tasa cayó con claridad en el grupo total (-8,46 puntos), y ese dato sí es sólido. Pero hay que ser honestos: en la submuestra de jóvenes de 15 a 24 años y en informalidad no hay suficientes personas encuestadas para cantar victoria ni prender alarmas."}
        </p>

        <div className="viz-block">
          <svg
            className="viz-svg"
            viewBox="0 0 640 206"
            role="img"
            aria-label={`Intervalos de confianza al 95% para cambios 2025 vs 2026 en Mujer x Técnica/Tecnológica en Neiva: Total Desempleo ${fmtSignedPp(mtTotal.td.diff_pp)} (robusto, p=${fmtP(mtTotal.td.p_val)}); Total Informalidad ${fmtSignedPp(mtTotal.inf_dane.diff_pp)} (sin potencia suficiente, p=${fmtP(mtTotal.inf_dane.p_val)}); Jóvenes 15-24 Desempleo ${fmtSignedPp(mtJov.td.diff_pp)} (sin potencia, p=${fmtP(mtJov.td.p_val)}); Jóvenes 15-24 Informalidad ${fmtSignedPp(mtJov.inf_dane.diff_pp)} (sin potencia, p=${fmtP(mtJov.inf_dane.p_val)}).`}
          >
            <title>
              Forest plot de cambios interanuales e IC 95% en Mujer × Técnica/Tecnológica (Neiva)
            </title>

            {/* Línea de referencia 0 pp */}
            <line
              x1={pZeroX}
              y1="10"
              x2={pZeroX}
              y2="178"
              stroke="#586a72"
              strokeWidth="1.4"
              strokeDasharray="4 3"
            />
            {[-20, -10, 0, 10, 20].map((tick) => (
              <text
                key={tick}
                x={pScale(tick)}
                y="196"
                textAnchor="middle"
                fontSize="10"
                fill="#586a72"
                fontFamily="JetBrains Mono, monospace"
              >
                {tick > 0 ? `+${tick}` : tick} pp
              </text>
            ))}

            {forestItems.map((item, idx) => {
              const y = 30 + idx * 42;
              const m = item.metric;
              const xPt = pScale(Math.max(pMin, Math.min(pMax, m.diff_pp)));
              const xLo = pScale(Math.max(pMin, m.ci_low));
              const xHi = pScale(Math.min(pMax, m.ci_high));
              const robust = m.has_sufficient_power;
              const strokeColor = robust ? "#1d664e" : "#7e4b08";

              return (
                <g key={item.id}>
                  <text
                    x="0"
                    y={y + 4}
                    fontSize="11.5"
                    fontWeight={robust ? "700" : "500"}
                    fill="#111c21"
                    fontFamily="Public Sans, sans-serif"
                  >
                    {item.label}
                  </text>
                  <line
                    x1={xLo}
                    y1={y}
                    x2={xHi}
                    y2={y}
                    stroke={strokeColor}
                    strokeWidth={robust ? "2.6" : "2"}
                    opacity={robust ? 1 : 0.75}
                  />
                  <line x1={xLo} y1={y - 5} x2={xLo} y2={y + 5} stroke={strokeColor} strokeWidth="1.6" />
                  <line x1={xHi} y1={y - 5} x2={xHi} y2={y + 5} stroke={strokeColor} strokeWidth="1.6" />
                  <circle
                    cx={xPt}
                    cy={y}
                    r="5.5"
                    fill={robust ? "#1d664e" : "#ffffff"}
                    stroke={strokeColor}
                    strokeWidth="2.2"
                  />
                  <text
                    x="638"
                    y={y + 4}
                    textAnchor="end"
                    fontSize="11"
                    fontWeight="700"
                    fill={strokeColor}
                    fontFamily="JetBrains Mono, monospace"
                  >
                    {fmtSignedPp(m.diff_pp)}
                  </text>
                </g>
              );
            })}
          </svg>
        </div>

        {/* Tarjetas de veredicto con etiquetas explícitas de potencia */}
        <div className="power-grid">
          <div className="power-card is-robust">
            <div className="power-card-head">
              <strong>
                {isTech ? "Total Mujer × Técnica — Desempleo" : "Todas las mujeres técnicas — Desempleo"}
              </strong>
              <span className="power-badge badge-robust">
                <CheckCircle2 size={13} aria-hidden="true" />
                {isTech ? "Cambio estadísticamente robusto" : "Mejora sólida en la encuesta"}
              </span>
            </div>
            <p className="power-card-body">
              Bajó de <strong>{mtTotal.td.est_25.toFixed(1)}%</strong> a{" "}
              <strong>{mtTotal.td.est_26.toFixed(1)}%</strong> (
              <strong className="num">{fmtSignedPp(mtTotal.td.diff_pp)}</strong>).{" "}
              {isTech
                ? `IC 95%: [${mtTotal.td.ci_low.toFixed(2)}, ${mtTotal.td.ci_high.toFixed(2)}] pp · p = ${fmtP(mtTotal.td.p_val)} · MDE 80% = ${mtTotal.td.mde_80_pp.toFixed(2)} pp.`
                : "Aquí sí hay suficientes encuestadas: la mejora de 20 a 12 de cada 100 es real."}
            </p>
          </div>

          <div className="power-card is-underpowered">
            <div className="power-card-head">
              <strong>
                {isTech
                  ? "Total Mujer × Técnica — Informalidad"
                  : "Todas las mujeres técnicas — Informalidad"}
              </strong>
              <span className="power-badge badge-lowpower">
                <AlertTriangle size={13} aria-hidden="true" />
                {isTech ? "Sin potencia estadística suficiente" : "Sin muestra suficiente para concluir"}
              </span>
            </div>
            <p className="power-card-body">
              Pasó de {mtTotal.inf_dane.est_25.toFixed(1)}% a {mtTotal.inf_dane.est_26.toFixed(1)}% (
              <span className="num">{fmtSignedPp(mtTotal.inf_dane.diff_pp)}</span>), pero{" "}
              {isTech
                ? `p = ${fmtP(mtTotal.inf_dane.p_val)} y el IC 95% [${mtTotal.inf_dane.ci_low.toFixed(2)}, ${mtTotal.inf_dane.ci_high.toFixed(2)}] pp cruza cero (MDE 80% = ${mtTotal.inf_dane.mde_80_pp.toFixed(2)} pp).`
                : "el margen de error es muy ancho: no alcanza para afirmar que haya subido de verdad."}
            </p>
          </div>

          <div className="power-card is-underpowered">
            <div className="power-card-head">
              <strong>
                {isTech
                  ? "Jóvenes 15–24 Mujer × Técnica — Desempleo e Informalidad"
                  : "Jóvenes de 15 a 24 años con título técnico"}
              </strong>
              <span className="power-badge badge-lowpower">
                <AlertTriangle size={13} aria-hidden="true" />
                {isTech ? "Sin potencia estadística suficiente" : "Sin muestra suficiente para concluir"}
              </span>
            </div>
            <p className="power-card-body">
              {isTech ? (
                <>
                  Con solo <strong className="num">{mtJov.n_ft_26}</strong> mujeres jóvenes técnicas en
                  fuerza de trabajo en 2026 (
                  <span className="mono">n_eff DSI = {mtJov.neff_dsi_26.toFixed(1)}</span>), el cambio
                  aparente en TD ({fmtSignedPp(mtJov.td.diff_pp)},{" "}
                  <span className="mono">p = {fmtP(mtJov.td.p_val)}</span>) requiere al menos{" "}
                  <strong className="num">{mtJov.td.mde_80_pp.toFixed(2)} pp</strong> para detectarse
                  con 80% de potencia. Informalidad 15–24: {fmtSignedPp(mtJov.inf_dane.diff_pp)} (p ={" "}
                  {fmtP(mtJov.inf_dane.p_val)}, MDE 80% = {mtJov.inf_dane.mde_80_pp.toFixed(2)} pp).
                </>
              ) : (
                <>
                  En los 9 meses de 2026 la encuesta solo alcanzó a entrevistar a{" "}
                  <strong className="num">{mtJov.n_ft_26}</strong> jóvenes de este grupo buscando o
                  con trabajo: son muy pocas personas para cantar victoria o prender alarmas sobre su
                  desempleo o informalidad.
                </>
              )}
            </p>
          </div>
        </div>

        {isTech && (
          <div className="tech-table-wrap" style={{ marginTop: "0.9rem" }}>
            <table className="tech-table">
              <thead>
                <tr>
                  <th>Estrato Mujer × Técnica/Tecnológica</th>
                  <th className="num">n FT (25/26)</th>
                  <th className="num">n_eff DSI (25/26)</th>
                  <th className="num">Δ TD (EE, p)</th>
                  <th className="num">MDE 80% TD</th>
                  <th className="num">Δ Inf DANE (EE, p)</th>
                  <th className="num">MDE 80% Inf</th>
                </tr>
              </thead>
              <tbody>
                {[mtTotal, mtJov, mt25].map((r) => (
                  <tr key={r.id}>
                    <td>{r.label}</td>
                    <td className="mono num">
                      {r.n_ft_25} / {r.n_ft_26}
                    </td>
                    <td className="mono num">
                      {r.neff_dsi_25.toFixed(1)} / {r.neff_dsi_26.toFixed(1)}
                    </td>
                    <td className="mono num">
                      <strong>{fmtSignedPp(r.td.diff_pp)}</strong> ({r.td.se_diff.toFixed(2)}, p=
                      {fmtP(r.td.p_val)})
                    </td>
                    <td className="mono num">{r.td.mde_80_pp.toFixed(2)} pp</td>
                    <td className="mono num">
                      {fmtSignedPp(r.inf_dane.diff_pp)} ({r.inf_dane.se_diff.toFixed(2)}, p=
                      {fmtP(r.inf_dane.p_val)})
                    </td>
                    <td className="mono num">{r.inf_dane.mde_80_pp.toFixed(2)} pp</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </article>

      {/* Pie de rigor de la Pestaña 2 */}
      <footer className="footer-rigor">
        <p style={{ margin: 0 }}>
          <strong>Rigor y transparencia:</strong>{" "}
          {isTech
            ? `${data.metadata.variance_note} ${data.metadata.causal_disclaimer} ${data.metadata.power_rule}`
            : "Auditoría construida con los 9 meses consecutivos Ene–Sep 2025 vs. Ene–Sep 2026 de la GEIH del DANE. Muestra tendencias observadas y descomposiciones estadísticas, no efectos causales ni predicciones individuales."}
        </p>
        <div className="footer-links">
          <button
            type="button"
            className="btn-link"
            onClick={(e) => onOpenModal(e.currentTarget)}
          >
            Abrir ficha metodológica completa
          </button>
          <span className="mono">
            neiva-economic-lab · v0.2 (GEIH DANE Ene–Sep 2025 vs. 2026)
          </span>
        </div>
      </footer>
    </div>
  );
}
