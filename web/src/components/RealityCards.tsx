import { useState } from "react";
import {
  CITY_META,
  CityBenchmark,
  CityCode,
  OraculoMetadata,
  PeerCityCode,
  ProfileRecord,
  ViewMode,
} from "../types";

interface RealityCardsProps {
  profile: ProfileRecord;
  peerCity: PeerCityCode;
  metadata: OraculoMetadata;
  cityBenchmarks: CityBenchmark[];
  viewMode: ViewMode;
  onOpenSmmlv2026: () => void;
}

type MirrorMetric = "td" | "inf" | "ing";

const ALL_CITIES: CityCode[] = ["41", "73", "63", "19", "50", "20"];

function fmtPct(v: number, decimals = 1): string {
  return `${(v * 100).toFixed(decimals)}%`;
}

function fmtPer100(v: number): number {
  return Math.round(v * 100);
}

function fmtCop(v: number): string {
  return new Intl.NumberFormat("es-CO", {
    style: "currency",
    currency: "COP",
    maximumFractionDigits: 0,
  }).format(v);
}

function fmtSmmlv(cop: number, smmlv: number): string {
  return (cop / smmlv).toFixed(2).replace(".", ",");
}

export function RealityCards({
  profile,
  peerCity,
  metadata,
  cityBenchmarks,
  viewMode,
  onOpenSmmlv2026,
}: RealityCardsProps) {
  const [mirrorMetric, setMirrorMetric] = useState<MirrorMetric>("td");
  const isTech = viewMode === "tecnica";

  const tdPct = profile.td_prob * 100;
  const tdPer100 = fmtPer100(profile.td_prob);
  const tdLowPer100 = fmtPer100(profile.td_ci_low);
  const tdHighPer100 = fmtPer100(profile.td_ci_high);
  const neivaBaseTd = metadata.neiva_annual_td_pct;
  const isMujerTecnica =
    profile.sexo === "Mujer" && profile.nivel_edu === "Técnica/Tecnológica";

  // Escala para gráfico SVG de TD
  const tdMaxScale = Math.max(45, Math.ceil((profile.td_ci_high * 100 + 4) / 5) * 5);
  const xTd = (valPct: number) => 12 + (Math.min(valPct, tdMaxScale) / tdMaxScale) * 356;

  // Escala para banda salarial
  const smmlv = metadata.smmlv_2025;
  const salMaxScale = Math.max(3_600_000, Math.ceil((profile.ing_p75 * 1.15) / 500_000) * 500_000);
  const xSal = (cop: number) => 16 + (Math.min(cop, salMaxScale) / salMaxScale) * 648;
  const p50Smmlv = fmtSmmlv(profile.ing_p50, smmlv);
  const p25Smmlv = fmtSmmlv(profile.ing_p25, smmlv);
  const p75Smmlv = fmtSmmlv(profile.ing_p75, smmlv);

  // Datos del Espejo Regional
  const neivaMirror = profile.city_mirror["41"];
  const peerMirror = profile.city_mirror[peerCity];
  const peerBench = cityBenchmarks.find((b) => b.area === peerCity);

  const mirrorRows = ALL_CITIES.map((code) => {
    const entry = profile.city_mirror[code];
    return {
      code,
      name: CITY_META[code].name,
      dept: CITY_META[code].dept,
      tdPct: entry.td_prob * 100,
      tdLowPct: entry.td_ci_low * 100,
      tdHighPct: entry.td_ci_high * 100,
      infPct: entry.inf_dane_prob * 100,
      ingP50: entry.ing_p50,
    };
  });

  const maxMirrorVal =
    mirrorMetric === "td"
      ? Math.max(...mirrorRows.map((r) => r.tdHighPct), 20)
      : mirrorMetric === "inf"
        ? 100
        : Math.max(...mirrorRows.map((r) => r.ingP50), 2_500_000);

  const infPenalty = metadata.structural_highlights.informality_penalty_pct;
  const opsDiff = metadata.structural_highlights.ops_gross_diff_pct;

  const infPer100 = fmtPer100(profile.inf_dane_prob);
  const infLowPer100 = fmtPer100(profile.inf_dane_ci_low);
  const infHighPer100 = fmtPer100(profile.inf_dane_ci_high);
  const opsPer100 = (profile.ops_prob * 100).toFixed(1);

  return (
    <>
      {/* Fila superior: Golpe 1 (Desempleo) y Golpe 2 (Informalidad + OPS) */}
      <div className="top-two-grid">
        {/* GOLPE 1: DESEMPLEO */}
        <article className="sheet" aria-labelledby="title-td">
          <div className="sheet-header">
            <h2 id="title-td" className="sheet-title">
              {isTech
                ? "Probabilidad estructural de desempleo"
                : "Riesgo de desempleo en Neiva"}
            </h2>
            {isTech && <span className="sheet-tag">CVE {profile.td_cve_pct.toFixed(1)}%</span>}
          </div>

          <div className="headline-row">
            <span
              className={`headline-figure ${tdPct >= neivaBaseTd + 5 ? "accent-alert" : "accent-neiva"}`}
            >
              {isTech ? fmtPct(profile.td_prob) : `${tdPer100} de cada 100`}
            </span>
            <span className="ci-pill">
              {isTech
                ? `IC 95%: ${fmtPct(profile.td_ci_low)} – ${fmtPct(profile.td_ci_high)}`
                : `Rango aproximado: ${tdLowPer100} a ${tdHighPer100} de cada 100 (${fmtPct(profile.td_prob)})`}
            </span>
          </div>

          <div className="viz-block">
            <svg
              className="viz-svg"
              viewBox="0 0 380 58"
              role="img"
              aria-label={`Desempleo estimado para este perfil en Neiva: ${fmtPct(profile.td_prob)}, rango al 95% entre ${fmtPct(profile.td_ci_low)} y ${fmtPct(profile.td_ci_high)}, comparado con el promedio anual de Neiva de ${neivaBaseTd.toFixed(1)}%.`}
            >
              <title>
                Desempleo estimado: {fmtPct(profile.td_prob)} (IC 95%: {fmtPct(profile.td_ci_low)} a{" "}
                {fmtPct(profile.td_ci_high)}) frente a Neiva {neivaBaseTd.toFixed(1)}%
              </title>
              <line x1="12" y1="26" x2="368" y2="26" stroke="#d7deda" strokeWidth="4" strokeLinecap="round" />
              <line
                x1={xTd(neivaBaseTd)}
                y1="6"
                x2={xTd(neivaBaseTd)}
                y2="40"
                stroke="#64757d"
                strokeWidth="1.5"
                strokeDasharray="3 3"
              />
              <text
                x={xTd(neivaBaseTd)}
                y="53"
                textAnchor="middle"
                fontSize="10"
                fill="#586a72"
                fontFamily="JetBrains Mono, monospace"
              >
                Neiva {neivaBaseTd.toFixed(1)}%
              </text>
              <line
                x1={xTd(profile.td_ci_low * 100)}
                y1="26"
                x2={xTd(profile.td_ci_high * 100)}
                y2="26"
                stroke={tdPct >= neivaBaseTd + 5 ? "#9a3219" : "#195872"}
                strokeWidth="5"
                strokeLinecap="round"
                opacity="0.35"
              />
              <circle
                cx={xTd(tdPct)}
                cy="26"
                r="6"
                fill={tdPct >= neivaBaseTd + 5 ? "#9a3219" : "#195872"}
                stroke="#ffffff"
                strokeWidth="2"
              />
              <text x="12" y="14" fontSize="9.5" fill="#586a72" fontFamily="JetBrains Mono, monospace">
                0%
              </text>
              <text
                x="368"
                y="14"
                textAnchor="end"
                fontSize="9.5"
                fill="#586a72"
                fontFamily="JetBrains Mono, monospace"
              >
                {tdMaxScale}%
              </text>
            </svg>
          </div>

          <p className="sheet-prose">
            En 2025, en el mercado laboral de Neiva aproximadamente{" "}
            <strong>{tdPer100} de cada 100 personas</strong> con este perfil que buscaron trabajo
            estuvieron desempleadas (frente a{" "}
            <strong>{Math.round(neivaBaseTd)} de cada 100</strong> en el promedio general de la
            ciudad).
          </p>

          {isMujerTecnica && (
            <div className="callout-inline">
              <strong>
                {isTech
                  ? "Desajuste estructural verificado (p = 0.0128):"
                  : "Brecha estructural detectada en Neiva:"}
              </strong>{" "}
              el mercado local absorbe menos demanda para <em>mujeres con formación técnica o tecnológica</em>,
              donde el desempleo casi duplica al de los hombres con el mismo nivel educativo.
            </div>
          )}
        </article>

        {/* GOLPE 2: INFORMALIDAD + OPS */}
        <article className="sheet" aria-labelledby="title-inf">
          <div className="sheet-header">
            <h2 id="title-inf" className="sheet-title">
              {isTech
                ? "Riesgo de informalidad y peso OPS"
                : "Trabajo informal y contratos OPS"}
            </h2>
            {isTech && <span className="sheet-tag">Proxy DANE / SS</span>}
          </div>

          <div className="headline-row">
            <span
              className={`headline-figure ${profile.inf_dane_prob >= 0.6 ? "accent-alert" : "accent-neiva"}`}
            >
              {isTech ? fmtPct(profile.inf_dane_prob) : `${infPer100} de cada 100`}
            </span>
            <span className="ci-pill">
              {isTech
                ? `IC 95%: ${fmtPct(profile.inf_dane_ci_low)} – ${fmtPct(profile.inf_dane_ci_high)}`
                : `Rango aproximado: ${infLowPer100} a ${infHighPer100} de cada 100 ocupados`}
            </span>
          </div>

          <div className="viz-block">
            <svg
              className="viz-svg"
              viewBox="0 0 380 62"
              role="img"
              aria-label={`Informalidad estimada: ${fmtPct(profile.inf_dane_prob)} por criterio DANE proxy y ${fmtPct(profile.inf_ss_prob)} por seguridad social, frente al promedio de Neiva de ${metadata.neiva_annual_inf_dane_pct.toFixed(1)}%.`}
            >
              <title>
                Informalidad Proxy DANE {fmtPct(profile.inf_dane_prob)} y Seguridad Social{" "}
                {fmtPct(profile.inf_ss_prob)}
              </title>
              <text x="0" y="13" fontSize="10.5" fill="#3c4d55" fontFamily="Public Sans, sans-serif" fontWeight="600">
                {isTech ? "Proxy DANE" : "Informalidad"}
              </text>
              <rect x="92" y="4" width="234" height="11" rx="2" fill="#eff2ee" />
              <rect
                x="92"
                y="4"
                width={234 * profile.inf_dane_prob}
                height="11"
                rx="2"
                fill="#195872"
              />
              <line
                x1={92 + 234 * profile.inf_dane_ci_low}
                y1="9.5"
                x2={92 + 234 * profile.inf_dane_ci_high}
                y2="9.5"
                stroke="#111c21"
                strokeWidth="1.8"
              />
              <text x="378" y="13" textAnchor="end" fontSize="10.5" fill="#111c21" fontFamily="JetBrains Mono, monospace">
                {fmtPct(profile.inf_dane_prob)}
              </text>

              <text x="0" y="36" fontSize="10.5" fill="#3c4d55" fontFamily="Public Sans, sans-serif" fontWeight="600">
                {isTech ? "Seg. Social" : "Sin salud+pen."}
              </text>
              <rect x="92" y="27" width="234" height="11" rx="2" fill="#eff2ee" />
              <rect
                x="92"
                y="27"
                width={234 * profile.inf_ss_prob}
                height="11"
                rx="2"
                fill="#64757d"
              />
              <line
                x1={92 + 234 * profile.inf_ss_ci_low}
                y1="32.5"
                x2={92 + 234 * profile.inf_ss_ci_high}
                y2="32.5"
                stroke="#111c21"
                strokeWidth="1.8"
              />
              <text x="378" y="36" textAnchor="end" fontSize="10.5" fill="#111c21" fontFamily="JetBrains Mono, monospace">
                {fmtPct(profile.inf_ss_prob)}
              </text>

              <line
                x1={92 + 234 * (metadata.neiva_annual_inf_dane_pct / 100)}
                y1="0"
                x2={92 + 234 * (metadata.neiva_annual_inf_dane_pct / 100)}
                y2="44"
                stroke="#7e4b08"
                strokeWidth="1.4"
                strokeDasharray="3 2"
              />
              <text
                x={92 + 234 * (metadata.neiva_annual_inf_dane_pct / 100)}
                y="56"
                textAnchor="middle"
                fontSize="9.5"
                fill="#7e4b08"
                fontFamily="JetBrains Mono, monospace"
              >
                Neiva {metadata.neiva_annual_inf_dane_pct.toFixed(1)}%
              </text>
            </svg>
          </div>

          <div className="sub-ledger">
            {isTech ? (
              <div className="ledger-item">
                <span className="ledger-label">Informalidad por Seguridad Social</span>
                <span className="ledger-value">{fmtPct(profile.inf_ss_prob)}</span>
                <span className="ledger-sub mono">
                  IC 95%: {fmtPct(profile.inf_ss_ci_low)} – {fmtPct(profile.inf_ss_ci_high)}
                </span>
              </div>
            ) : (
              <div className="ledger-item">
                <span className="ledger-label">Sin cotizar a salud y pensión</span>
                <span className="ledger-value">{fmtPer100(profile.inf_ss_prob)} de cada 100</span>
                <span className="ledger-sub">Sobre el total de ocupados del perfil</span>
              </div>
            )}
            <div className="ledger-item">
              <span className="ledger-label">
                {isTech
                  ? "Contratos OPS (sobre OCI == 1)"
                  : "Por honorarios / OPS (del total de ocupados)"}
              </span>
              <span className="ledger-value">
                {isTech ? fmtPct(profile.ops_prob) : `${opsPer100} de cada 100`}
              </span>
              <span className="ledger-sub">
                {isTech ? (
                  <span className="mono">
                    IC 95%: {fmtPct(profile.ops_ci_low)} – {fmtPct(profile.ops_ci_high)}
                  </span>
                ) : (
                  "Calculado sobre todos los ocupados, no solo independientes"
                )}
              </span>
            </div>
          </div>

          <p className="sheet-prose">
            {isTech ? (
              <>
                Probabilidad de trabajar sin cotización conjunta a salud y pensión o en unidades sin
                registro mercantil/contabilidad. Promedio anual OPS en Neiva:{" "}
                <strong className="num">{metadata.neiva_annual_ops_pct.toFixed(2)}%</strong> del
                total de ocupados.
              </>
            ) : (
              <>
                Cerca de <strong>{infPer100} de cada 100 personas ocupadas</strong> con este perfil
                trabajan sin seguridad social completa o en negocios sin registro mercantil ni
                contabilidad formal.
              </>
            )}
          </p>
        </article>
      </div>

      {/* GOLPE 3: BANDA SALARIAL CONDICIONAL */}
      <article className="sheet" aria-labelledby="title-ing">
        <div className="sheet-header">
          <h2 id="title-ing" className="sheet-title">
            {isTech
              ? "Banda salarial condicional mensual (p25 · Mediana p50 · p75)"
              : "Cuánto suele ganar al mes una persona ocupada con este perfil"}
          </h2>
          <span className="sheet-tag">
            {isTech ? "COP 2025 · P6430 != 6" : "Pesos colombianos 2025"}
          </span>
        </div>

        <div className="headline-row">
          <span className="headline-figure accent-neiva">{fmtCop(profile.ing_p50)}/mes</span>
          <span className="smmlv-equiv">({p50Smmlv} SMMLV de 2025)</span>
          {!isTech && (
            <span className="human-subhead">
              La mitad gana menos de {fmtCop(profile.ing_p50)} al mes
            </span>
          )}
          <span className="ci-pill">
            {isTech
              ? `Mediana p50 · IC 95% boot: ${fmtCop(profile.ing_p50_ci_low)} – ${fmtCop(profile.ing_p50_ci_high)}`
              : `Rango aproximado: ${fmtCop(profile.ing_p50_ci_low)} – ${fmtCop(profile.ing_p50_ci_high)}`}
          </span>
        </div>

        <div className="viz-block">
          <svg
            className="viz-svg"
            viewBox="0 0 680 76"
            role="img"
            aria-label={`Banda salarial mensual estimada en Neiva: 25% gana menos de ${fmtCop(profile.ing_p25)}, la mitad gana menos de ${fmtCop(profile.ing_p50)} (rango ${fmtCop(profile.ing_p50_ci_low)} a ${fmtCop(profile.ing_p50_ci_high)}) y 25% supera ${fmtCop(profile.ing_p75)}. Salario mínimo 2025: ${fmtCop(smmlv)}.`}
          >
            <title>
              Banda salarial mensual: p25 {fmtCop(profile.ing_p25)}, mediana {fmtCop(profile.ing_p50)},
              p75 {fmtCop(profile.ing_p75)} frente al SMMLV {fmtCop(smmlv)}
            </title>
            <line x1="16" y1="34" x2="664" y2="34" stroke="#e2e7e4" strokeWidth="6" strokeLinecap="round" />
            <rect
              x={xSal(profile.ing_p25)}
              y="26"
              width={Math.max(4, xSal(profile.ing_p75) - xSal(profile.ing_p25))}
              height="16"
              rx="3"
              fill="#c9dfe8"
              stroke="#195872"
              strokeWidth="1.2"
            />
            <line
              x1={xSal(smmlv)}
              y1="22"
              x2={xSal(smmlv)}
              y2="56"
              stroke="#9a3219"
              strokeWidth="1.6"
              strokeDasharray="3 3"
            />
            <text
              x={xSal(smmlv)}
              y="70"
              textAnchor="middle"
              fontSize="10.5"
              fill="#9a3219"
              fontFamily="JetBrains Mono, monospace"
            >
              SMMLV $1.42M
            </text>
            <circle cx={xSal(profile.ing_p25)} cy="34" r="4.5" fill="#195872" />
            <circle cx={xSal(profile.ing_p75)} cy="34" r="4.5" fill="#195872" />
            <circle cx={xSal(profile.ing_p50)} cy="34" r="7" fill="#103e52" stroke="#ffffff" strokeWidth="2" />
            <text
              x={Math.max(66, xSal(profile.ing_p25))}
              y="14"
              textAnchor="middle"
              fontSize="10.5"
              fill="#3c4d55"
              fontFamily="JetBrains Mono, monospace"
            >
              p25: {fmtCop(profile.ing_p25)}
            </text>
            <text
              x={Math.min(614, xSal(profile.ing_p75))}
              y="14"
              textAnchor="middle"
              fontSize="10.5"
              fill="#3c4d55"
              fontFamily="JetBrains Mono, monospace"
            >
              p75: {fmtCop(profile.ing_p75)}
            </text>
          </svg>
        </div>

        <div className="sub-ledger">
          <div className="ledger-item">
            <span className="ledger-label">
              {isTech ? "Cuartil inferior (p25)" : "1 de cada 4 gana menos de"}
            </span>
            <span className="ledger-value">{fmtCop(profile.ing_p25)}/mes</span>
            <span className="ledger-sub mono">({p25Smmlv} SMMLV de 2025)</span>
          </div>
          <div className="ledger-item">
            <span className="ledger-label">
              {isTech ? "Cuartil superior (p75)" : "1 de cada 4 supera"}
            </span>
            <span className="ledger-value">{fmtCop(profile.ing_p75)}/mes</span>
            <span className="ledger-sub mono">({p75Smmlv} SMMLV de 2025)</span>
          </div>
        </div>

        <div className="smmlv-note">
          <p style={{ margin: 0 }}>
            Cifras observadas de la GEIH Anual 2025 en pesos de 2025 (SMMLV: $1.423.500). En 2026 el
            salario mínimo subió 23% a $1.750.905; no ajustamos estos valores automáticamente porque
            cerca de la mitad del empleo en Neiva es informal y no recibe ese aumento por decreto.
          </p>
          <button type="button" className="smmlv-cta-btn" onClick={onOpenSmmlv2026}>
            Ver qué pasó realmente en Ene–Sep 2026 →
          </button>
        </div>

        <div className="context-grid">
          <div className="context-col">
            <h4>Penalidad asimétrica de la informalidad</h4>
            <p>
              A igualdad de horas trabajadas y perfil en Neiva, trabajar en la informalidad se
              asocia con ingresos{" "}
              <strong className="num">{infPenalty.p25.toFixed(1)}%</strong> menores en la parte baja
              (p25), <strong className="num">{infPenalty.p50.toFixed(1)}%</strong> en la mitad (p50)
              y <strong className="num">{infPenalty.p75.toFixed(1)}%</strong> en la parte alta
              (p75): el castigo golpea el doble a quienes menos ganan.
            </p>
          </div>
          <div className="context-col">
            <h4>La trampa bruto vs. neto de los contratos OPS</h4>
            <p>
              Quienes trabajan por prestación de servicios (OPS) facturan un ingreso bruto{" "}
              <strong className="num">+{opsDiff.p50.toFixed(1)}%</strong> mayor en mediana (
              <strong className="num">+{opsDiff.p25.toFixed(1)}%</strong> en p25), pero sin prima,
              cesantías, vacaciones pagas ni aporte patronal: deben pagar toda su PILA de su bolsillo.
            </p>
          </div>
        </div>
      </article>

      {/* GOLPE 4: ESPEJO REGIONAL */}
      <article className="sheet" aria-labelledby="title-mirror">
        <div className="sheet-header">
          <h2 id="title-mirror" className="sheet-title">
            Espejo regional: este mismo perfil en Neiva vs. 5 ciudades pares
          </h2>
          <div className="mirror-tabs" role="tablist" aria-label="Métrica del espejo regional">
            <button
              type="button"
              role="tab"
              className="mirror-tab"
              aria-selected={mirrorMetric === "td"}
              onClick={() => setMirrorMetric("td")}
            >
              Desempleo
            </button>
            <button
              type="button"
              role="tab"
              className="mirror-tab"
              aria-selected={mirrorMetric === "inf"}
              onClick={() => setMirrorMetric("inf")}
            >
              Informalidad
            </button>
            <button
              type="button"
              role="tab"
              className="mirror-tab"
              aria-selected={mirrorMetric === "ing"}
              onClick={() => setMirrorMetric("ing")}
            >
              Salario mediano
            </button>
          </div>
        </div>

        <p className="sheet-prose">
          Comparando este mismo perfil entre <strong>Neiva</strong> y{" "}
          <strong>{CITY_META[peerCity].name}</strong>: en desempleo{" "}
          <span className="mono">
            {fmtPct(neivaMirror.td_prob)} vs. {fmtPct(peerMirror.td_prob)}
          </span>
          , en informalidad{" "}
          <span className="mono">
            {fmtPct(neivaMirror.inf_dane_prob)} vs. {fmtPct(peerMirror.inf_dane_prob)}
          </span>{" "}
          y en ingreso mediano{" "}
          <span className="mono">
            {fmtCop(neivaMirror.ing_p50)} vs. {fmtCop(peerMirror.ing_p50)}
          </span>
          .
          {isTech && peerBench && (
            <>
              {" "}
              Efecto fijo condicional de {CITY_META[peerCity].name} vs. Neiva (Modelo 4):{" "}
              <strong className="mono">
                TD {peerBench.td_ame_pp >= 0 ? "+" : ""}
                {peerBench.td_ame_pp.toFixed(2)} pp
              </strong>
              ,{" "}
              <strong className="mono">
                Inf. {peerBench.inf_ame_pp >= 0 ? "+" : ""}
                {peerBench.inf_ame_pp.toFixed(2)} pp
              </strong>
              ,{" "}
              <strong className="mono">
                p50 {peerBench.ing_p50_pct >= 0 ? "+" : ""}
                {peerBench.ing_p50_pct.toFixed(1)}%
              </strong>
              .
            </>
          )}
        </p>

        <table className="mirror-table">
          <thead>
            <tr>
              <th>Ciudad</th>
              <th className="bar-cell">Comparación visual</th>
              <th className="num-col">
                {mirrorMetric === "td"
                  ? isTech
                    ? "TD perfil [IC 95%]"
                    : "Desempleo estimado"
                  : mirrorMetric === "inf"
                    ? "Informalidad"
                    : "Salario mediano"}
              </th>
              <th className="num-col">Diferencia vs. Neiva</th>
            </tr>
          </thead>
          <tbody>
            {mirrorRows.map((row) => {
              const isNeiva = row.code === "41";
              const isPeer = row.code === peerCity;
              const val =
                mirrorMetric === "td"
                  ? row.tdPct
                  : mirrorMetric === "inf"
                    ? row.infPct
                    : row.ingP50;
              const neivaVal =
                mirrorMetric === "td"
                  ? neivaMirror.td_prob * 100
                  : mirrorMetric === "inf"
                    ? neivaMirror.inf_dane_prob * 100
                    : neivaMirror.ing_p50;

              const barPct = Math.min(100, (val / maxMirrorVal) * 100);
              const diffLabel = isNeiva
                ? "Referencia"
                : mirrorMetric === "ing"
                  ? `${(((val - neivaVal) / neivaVal) * 100 >= 0 ? "+" : "")}${(((val - neivaVal) / neivaVal) * 100).toFixed(1)}%`
                  : `${val - neivaVal >= 0 ? "+" : ""}${(val - neivaVal).toFixed(1)} pp`;

              return (
                <tr
                  key={row.code}
                  className={isNeiva ? "row-neiva" : isPeer ? "row-peer" : undefined}
                >
                  <td>
                    {row.name} {isTech && <span className="sheet-tag">({row.code})</span>}
                  </td>
                  <td className="bar-cell">
                    <div className="bar-track">
                      <div
                        className={`bar-fill ${isNeiva ? "is-neiva" : isPeer ? "is-peer" : "is-other"}`}
                        style={{ width: `${barPct}%` }}
                      />
                    </div>
                  </td>
                  <td className="num-col">
                    {mirrorMetric === "td"
                      ? isTech
                        ? `${row.tdPct.toFixed(1)}% [${row.tdLowPct.toFixed(1)}–${row.tdHighPct.toFixed(1)}%]`
                        : `${row.tdPct.toFixed(1)}% (${Math.round(row.tdPct)}/100)`
                      : mirrorMetric === "inf"
                        ? `${row.infPct.toFixed(1)}%`
                        : fmtCop(row.ingP50)}
                  </td>
                  <td className="num-col">{diffLabel}</td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </article>
    </>
  );
}
