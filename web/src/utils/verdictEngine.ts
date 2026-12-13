import { OraculoMetadata, ProfileRecord } from "../types";

export type VerdictTone = "alert" | "peer" | "neiva" | "formal";

export interface ProfileVerdict {
  tone: VerdictTone;
  kicker: string;
  headline: string;
  summary: string;
  shortSummaryForCard: string;
  hoursForOneSmmlv: number;
  smmlvMultiple: number;
  bullets: {
    informalidad: string;
    ops: string;
    horas: string;
  };
}

// Jornada legal vigente en Colombia durante 2025: 44 h/sem × 4,33 sem/mes = 190,52 h/mes
const STATUTORY_MONTHLY_HOURS_2025 = 44 * 4.33;

function fmtCop(v: number): string {
  return new Intl.NumberFormat("es-CO", {
    style: "currency",
    currency: "COP",
    maximumFractionDigits: 0,
  }).format(v);
}

export function buildProfileVerdict(
  profile: ProfileRecord,
  oppositeSexProfile: ProfileRecord | undefined,
  metadata: OraculoMetadata
): ProfileVerdict {
  const neivaAvgTd = metadata.neiva_annual_td_pct / 100;
  const tdPer100 = Math.round(profile.td_prob * 100);
  const neivaTdPer100 = Math.round(metadata.neiva_annual_td_pct);
  const tdRatio = profile.td_prob / neivaAvgTd;
  const oppTdPer100 = oppositeSexProfile ? Math.round(oppositeSexProfile.td_prob * 100) : null;
  const genderTdGapPp = oppositeSexProfile
    ? (profile.td_prob - oppositeSexProfile.td_prob) * 100
    : 0;

  const infDanePer100 = Math.round(profile.inf_dane_prob * 100);
  const infSsPer100 = Math.round(profile.inf_ss_prob * 100);
  const opsPer100 = Math.round(profile.ops_prob * 100);
  const smmlv = metadata.smmlv_2025;
  const smmlvMultiple = profile.ing_p50 / smmlv;
  const smmlvStr = smmlvMultiple.toFixed(2).replace(".", ",");
  const hoursForOneSmmlv = Math.max(
    1,
    Math.round(STATUTORY_MONTHLY_HOURS_2025 * (smmlv / profile.ing_p50))
  );

  let tone: VerdictTone = "neiva";
  let kicker = "VEREDICTO DEL MERCADO EN NEIVA (GEIH 2025)";
  let headline = "";
  let summary = "";
  let shortSummaryForCard = "";

  if (
    profile.sexo === "Mujer" &&
    profile.nivel_edu === "Técnica/Tecnológica" &&
    oppTdPer100 !== null &&
    genderTdGapPp >= 5
  ) {
    tone = "alert";
    kicker = "ALERTA DE BRECHA ESTRUCTURAL EN NEIVA";
    headline =
      "Diploma técnico en mano, pero el mercado de Neiva les cierra la puerta al doble que a un hombre igual.";
    summary = `En 2025, ${tdPer100} de cada 100 mujeres con este perfil que buscaron empleo quedaron por fuera (${tdRatio.toFixed(1)}× el promedio de la ciudad), frente a ${oppTdPer100} de cada 100 hombres con la misma edad y el mismo título.`;
    shortSummaryForCard = `${tdPer100} de cada 100 sin empleo (${tdRatio.toFixed(1)}× el promedio de Neiva), frente a ${oppTdPer100} de cada 100 hombres con el mismo perfil.`;
  } else if (profile.td_prob >= neivaAvgTd * 2) {
    tone = "alert";
    kicker = "PUERTA CERRADA EN EL MERCADO LOCAL";
    headline =
      tdRatio >= 2.8
        ? "En Neiva, buscar empleo con este perfil enfrenta casi el triple de puerta cerrada que el promedio."
        : "En Neiva, conseguir contrato con este perfil cuesta el doble de puerta cerrada que el promedio.";
    summary = `Aproximadamente ${tdPer100} de cada 100 personas con este perfil que salieron a buscar trabajo estuvieron desempleadas (frente a ${neivaTdPer100} de cada 100 en Neiva), y cuando consiguen ocupación la mediana queda en ${fmtCop(profile.ing_p50)}/mes.`;
    shortSummaryForCard = `${tdPer100} de cada 100 buscando trabajo sin engancharse (promedio Neiva: ${neivaTdPer100}), con mediana de ${fmtCop(profile.ing_p50)}/mes.`;
  } else if (profile.inf_dane_prob >= 0.65 && profile.ing_p50 <= smmlv) {
    tone = "peer";
    kicker = "TRAMPA DEL REBUSQUE SIN RED";
    headline =
      "Aquí no falta trabajo: lo que falta en Neiva es un contrato formal que pague siquiera el mínimo.";
    summary = `Aunque el desempleo es de ${tdPer100} de cada 100, ${infDanePer100} de cada 100 ocupados trabajan en la informalidad y la mitad gana menos de ${fmtCop(profile.ing_p50)} al mes (${smmlvStr} SMMLV de 2025).`;
    shortSummaryForCard = `${infDanePer100} de cada 100 en la informalidad y mitad ganando menos de ${fmtCop(profile.ing_p50)}/mes (${smmlvStr} SMMLV 2025).`;
  } else if (profile.ops_prob >= 0.08) {
    tone = "neiva";
    kicker = "TÍTULO PROFESIONAL CON PEAJE OPS";
    headline =
      "Hay título y mejores ingresos brutos, pero el mercado neivano cobra peaje en contratos OPS.";
    summary = `Cerca de ${opsPer100} de cada 100 ocupados con este perfil trabajan por prestación de servicios (sin prestaciones ni aporte patronal) y ${tdPer100} de cada 100 en fuerza laboral enfrentan desempleo.`;
    shortSummaryForCard = `${opsPer100} de cada 100 ocupados en contratos OPS (PILA y meses en blanco de su bolsillo); mediana de ${fmtCop(profile.ing_p50)}/mes.`;
  } else if (profile.inf_dane_prob > 0.5) {
    tone = "peer";
    kicker = "OCUPACIÓN SIN BLINDAJE SOCIAL";
    headline =
      "Conseguir ocupación es posible, pero más de la mitad del camino en Neiva cae sin seguridad social.";
    summary = `${infDanePer100} de cada 100 ocupados con este perfil están en la informalidad y la mitad gana menos de ${fmtCop(profile.ing_p50)} al mes (${smmlvStr} SMMLV de 2025).`;
    shortSummaryForCard = `${infDanePer100} de cada 100 ocupados en la informalidad; mediana de ${fmtCop(profile.ing_p50)}/mes (${smmlvStr} SMMLV 2025).`;
  } else if (profile.ing_p50 <= smmlv) {
    tone = "peer";
    kicker = "TECHO SALARIAL APRETADO";
    headline =
      "Menor riesgo de desempleo, pero el salario mediano en Neiva no logra despegarse del mínimo.";
    summary = `El desempleo se ubica en ${tdPer100} de cada 100 y la informalidad en ${infDanePer100} de cada 100, pero la mitad de quienes trabajan gana menos de ${fmtCop(profile.ing_p50)}/mes (${smmlvStr} SMMLV de 2025).`;
    shortSummaryForCard = `Desempleo de ${tdPer100} de cada 100, pero mediana salarial contenida en ${fmtCop(profile.ing_p50)}/mes (${smmlvStr} SMMLV 2025).`;
  } else {
    tone = "formal";
    kicker = "PERFIL MÁS PROTEGIDO EN NEIVA";
    headline =
      "Mejor posición relativa frente al promedio local, aunque el mercado de Neiva no blinda a nadie del todo.";
    summary = `El desempleo estimado es de ${tdPer100} de cada 100 (Neiva: ${neivaTdPer100}), la informalidad baja a ${infDanePer100} de cada 100 y la mediana salarial alcanza ${fmtCop(profile.ing_p50)}/mes (${smmlvStr} SMMLV de 2025).`;
    shortSummaryForCard = `Desempleo de ${tdPer100} de cada 100, informalidad de ${infDanePer100} de cada 100 y mediana de ${fmtCop(profile.ing_p50)}/mes.`;
  }

  const opsExtra = metadata.structural_highlights.ops_gross_diff_pct.p50.toFixed(1);

  return {
    tone,
    kicker,
    headline,
    summary,
    shortSummaryForCard,
    hoursForOneSmmlv,
    smmlvMultiple,
    bullets: {
      informalidad: `${infSsPer100} de cada 100 ocupados trabajan sin incapacidad paga, sin prima ni cotización a pensión.`,
      ops: `${opsPer100} de cada 100 ocupados están por honorarios/OPS: PILA, vacaciones y meses en blanco salen de tu bolsillo (aunque facturen +${opsExtra}% bruto).`,
      horas: `A la mediana estimada (${fmtCop(profile.ing_p50)}/mes, ${smmlvStr} SMMLV 2025), reunir 1 salario mínimo de 2025 equivale a ~${hoursForOneSmmlv} horas de trabajo (jornada legal 2025: 44 h/sem).`,
    },
  };
}
