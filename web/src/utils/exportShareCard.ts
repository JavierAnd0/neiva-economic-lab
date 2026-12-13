import { OraculoMetadata, ProfileRecord } from "../types";
import { buildProfileVerdict, VerdictTone } from "./verdictEngine";

const DEFAULT_SITE_URL = "https://javierand0.github.io/neiva-economic-lab/";

function fmtCop(v: number): string {
  return new Intl.NumberFormat("es-CO", {
    style: "currency",
    currency: "COP",
    maximumFractionDigits: 0,
  }).format(v);
}

function drawRoundedRect(
  ctx: CanvasRenderingContext2D,
  x: number,
  y: number,
  w: number,
  h: number,
  r: number
) {
  ctx.beginPath();
  ctx.moveTo(x + r, y);
  ctx.lineTo(x + w - r, y);
  ctx.quadraticCurveTo(x + w, y, x + w, y + r);
  ctx.lineTo(x + w, y + h - r);
  ctx.quadraticCurveTo(x + w, y + h, x + w - r, y + h);
  ctx.lineTo(x + r, y + h);
  ctx.quadraticCurveTo(x, y + h, x, y + h - r);
  ctx.lineTo(x, y + r);
  ctx.quadraticCurveTo(x, y, x + r, y);
  ctx.closePath();
}

function drawWrappedText(
  ctx: CanvasRenderingContext2D,
  text: string,
  x: number,
  y: number,
  maxWidth: number,
  lineHeight: number,
  maxLines: number
): number {
  const words = text.split(/\s+/);
  const lines: string[] = [];
  let current = "";

  for (const word of words) {
    const candidate = current ? `${current} ${word}` : word;
    if (ctx.measureText(candidate).width <= maxWidth) {
      current = candidate;
    } else {
      if (current) lines.push(current);
      current = word;
      if (lines.length === maxLines - 1) {
        break;
      }
    }
  }
  if (current && lines.length < maxLines) {
    lines.push(current);
  }

  // Si sobraron palabras, truncar la última línea con elipsis limpia
  const consumed = lines.join(" ").split(/\s+/).length;
  if (consumed < words.length && lines.length > 0) {
    let last = lines[lines.length - 1];
    while (ctx.measureText(`${last}…`).width > maxWidth && last.length > 4) {
      last = last.slice(0, -1).trimEnd();
    }
    lines[lines.length - 1] = `${last}…`;
  }

  let cursorY = y;
  for (const line of lines) {
    ctx.fillText(line, x, cursorY);
    cursorY += lineHeight;
  }
  return cursorY;
}

function tonePalette(tone: VerdictTone) {
  switch (tone) {
    case "alert":
      return { bg: "#fdf3ee", border: "#e3b4a2", accent: "#9a3219" };
    case "peer":
      return { bg: "#faf4e8", border: "#dec79e", accent: "#7e4b08" };
    case "formal":
      return { bg: "#eef6f2", border: "#a8cfc0", accent: "#1d664e" };
    default:
      return { bg: "#edf4f7", border: "#b3ceda", accent: "#195872" };
  }
}

export async function renderShareCardDataUrl(
  profile: ProfileRecord,
  oppositeSexProfile: ProfileRecord | undefined,
  metadata: OraculoMetadata
): Promise<string> {
  if (typeof document !== "undefined" && document.fonts?.ready) {
    try {
      await document.fonts.ready;
    } catch {
      // Fallback limpio a fuentes del sistema
    }
  }

  const W = 1080;
  const H = 1350;
  const canvas = document.createElement("canvas");
  canvas.width = W;
  canvas.height = H;
  const ctx = canvas.getContext("2d");
  if (!ctx) {
    throw new Error("No fue posible inicializar el lienzo 2D para generar la tarjeta.");
  }

  const verdict = buildProfileVerdict(profile, oppositeSexProfile, metadata);
  const palette = tonePalette(verdict.tone);
  const siteUrl =
    ((import.meta.env.VITE_SITE_URL as string | undefined)?.trim() || DEFAULT_SITE_URL).replace(
      /\/+$/,
      ""
    );
  const cleanUrlLabel = siteUrl.replace(/^https?:\/\//, "");

  // 1. Fondo papel mineral
  ctx.fillStyle = "#f5f6f3";
  ctx.fillRect(0, 0, W, H);

  // Borde exterior sobrio de certificado
  ctx.strokeStyle = "#d7deda";
  ctx.lineWidth = 4;
  ctx.strokeRect(20, 20, W - 40, H - 40);

  // 2. Cabecera institucional oscura
  ctx.fillStyle = "#12262f";
  ctx.fillRect(20, 20, W - 40, 200);
  ctx.fillStyle = "#c68b2c";
  ctx.fillRect(20, 220, W - 40, 7);

  ctx.fillStyle = "#b6c7cf";
  ctx.font = '600 18px "JetBrains Mono", ui-monospace, Menlo, monospace';
  ctx.fillText("NEIVA ECONOMIC LAB  ·  OBSERVATORIO ABIERTO GEIH DANE 2025", 64, 72);

  ctx.fillStyle = "#f4f7f8";
  ctx.font = '700 42px "Source Serif 4", Georgia, serif';
  ctx.fillText("Certificado de Realidad Laboral — Neiva", 64, 134);

  ctx.fillStyle = "#b6c7cf";
  ctx.font = '400 21px "Public Sans", -apple-system, sans-serif';
  ctx.fillText(
    "Radiografía estructural anónima (12 meses oficiales del DANE · cero datos personales)",
    64,
    182
  );

  // 3. Franja del perfil seleccionado
  drawRoundedRect(ctx, 64, 256, 952, 92, 8);
  ctx.fillStyle = "#ffffff";
  ctx.fill();
  ctx.strokeStyle = "#d7deda";
  ctx.lineWidth = 2;
  ctx.stroke();

  ctx.fillStyle = "#195872";
  ctx.fillRect(64, 256, 10, 92);

  ctx.fillStyle = "#586a72";
  ctx.font = '600 15px "JetBrains Mono", ui-monospace, Menlo, monospace';
  ctx.fillText("PERFIL ANÓNIMO CONSULTADO", 94, 286);

  const profileTitle = `${profile.sexo} · ${profile.grupo_edad} años · ${profile.nivel_edu} · ${
    profile.jefe_hogar === "Jefe" ? "Jefe(a) de hogar" : "No jefe(a)"
  }`;
  ctx.fillStyle = "#111c21";
  let titleSize = 26;
  ctx.font = `700 ${titleSize}px "Public Sans", -apple-system, sans-serif`;
  while (ctx.measureText(profileTitle).width > 896 && titleSize > 20) {
    titleSize -= 1;
    ctx.font = `700 ${titleSize}px "Public Sans", -apple-system, sans-serif`;
  }
  ctx.fillText(profileTitle, 94, 326);

  // 4. Caja de Veredicto Editorial
  drawRoundedRect(ctx, 64, 372, 952, 246, 10);
  ctx.fillStyle = palette.bg;
  ctx.fill();
  ctx.strokeStyle = palette.border;
  ctx.lineWidth = 2;
  ctx.stroke();

  ctx.fillStyle = palette.accent;
  ctx.font = '700 16px "JetBrains Mono", ui-monospace, Menlo, monospace';
  ctx.fillText(verdict.kicker, 94, 408);

  ctx.fillStyle = "#111c21";
  ctx.font = '700 32px "Source Serif 4", Georgia, serif';
  const afterHeadlineY = drawWrappedText(ctx, verdict.headline, 94, 452, 892, 41, 2);

  ctx.fillStyle = "#3c4d55";
  ctx.font = '400 22px "Public Sans", -apple-system, sans-serif';
  drawWrappedText(ctx, verdict.shortSummaryForCard, 94, Math.max(afterHeadlineY + 10, 540), 892, 30, 2);

  // 5. Tres tarjetas grandes de realidad (Desempleo, Sin Seg. Social, Mediana salarial)
  const tdPer100 = Math.round(profile.td_prob * 100);
  const infSsPer100 = Math.round(profile.inf_ss_prob * 100);
  const smmlvStr = verdict.smmlvMultiple.toFixed(2).replace(".", ",");

  const cards = [
    {
      label: "DESEMPLEO",
      big: `${tdPer100} de cada 100`,
      color: profile.td_prob >= 0.15 ? "#9a3219" : "#195872",
      sub1: `${(profile.td_prob * 100).toFixed(1)}% (Neiva: ${metadata.neiva_annual_td_pct.toFixed(1)}%)`,
      sub2: "Buscando empleo sin enganche",
    },
    {
      label: "SIN SEGURIDAD SOCIAL",
      big: `${infSsPer100} de cada 100`,
      color: profile.inf_ss_prob >= 0.55 ? "#9a3219" : "#195872",
      sub1: `${(profile.inf_ss_prob * 100).toFixed(1)}% sin salud+pensión`,
      sub2: "Sin prima ni incapacidad paga",
    },
    {
      label: "MEDIANA SALARIAL 2025",
      big: fmtCop(profile.ing_p50),
      color: "#111c21",
      sub1: `${smmlvStr} SMMLV de 2025`,
      sub2: `~${verdict.hoursForOneSmmlv} h para 1 SMMLV`,
    },
  ];

  const cardY = 646;
  const cardW = 300;
  const cardH = 278;
  const cardGap = 26;

  cards.forEach((c, i) => {
    const cx = 64 + i * (cardW + cardGap);
    drawRoundedRect(ctx, cx, cardY, cardW, cardH, 8);
    ctx.fillStyle = "#ffffff";
    ctx.fill();
    ctx.strokeStyle = "#d7deda";
    ctx.lineWidth = 2;
    ctx.stroke();

    ctx.fillStyle = "#586a72";
    ctx.font = '700 15px "JetBrains Mono", ui-monospace, Menlo, monospace';
    ctx.fillText(c.label, cx + 22, cardY + 42);

    ctx.fillStyle = c.color;
    let bigFont = i === 2 ? 36 : 38;
    ctx.font = `700 ${bigFont}px "Source Serif 4", Georgia, serif`;
    while (ctx.measureText(c.big).width > cardW - 44 && bigFont > 26) {
      bigFont -= 1;
      ctx.font = `700 ${bigFont}px "Source Serif 4", Georgia, serif`;
    }
    ctx.fillText(c.big, cx + 22, cardY + 122);

    ctx.fillStyle = "#111c21";
    ctx.font = '600 17px "JetBrains Mono", ui-monospace, Menlo, monospace';
    ctx.fillText(c.sub1, cx + 22, cardY + 188);

    ctx.fillStyle = "#586a72";
    ctx.font = '400 17px "Public Sans", -apple-system, sans-serif';
    drawWrappedText(ctx, c.sub2, cx + 22, cardY + 226, cardW - 44, 23, 2);
  });

  // 6. Recibo de vida cotidiana + Sello irónico oficial
  drawRoundedRect(ctx, 64, 954, 952, 166, 8);
  ctx.fillStyle = "#ffffff";
  ctx.fill();
  ctx.strokeStyle = "#d7deda";
  ctx.lineWidth = 2;
  ctx.stroke();

  ctx.fillStyle = "#586a72";
  ctx.font = '700 15px "JetBrains Mono", ui-monospace, Menlo, monospace';
  ctx.fillText("LO QUE SIGNIFICA EN LA CALLE:", 92, 992);

  ctx.fillStyle = "#3c4d55";
  ctx.font = '400 19px "Public Sans", -apple-system, sans-serif';
  const opsPer100 = Math.round(profile.ops_prob * 100);
  drawWrappedText(
    ctx,
    `• ${opsPer100} de cada 100 ocupados trabajan por OPS: PILA, vacaciones y meses en blanco salen de su bolsillo.`,
    92,
    1026,
    518,
    26,
    2
  );
  drawWrappedText(
    ctx,
    `• Pesos observados 2025 (SMMLV: ${fmtCop(metadata.smmlv_2025)}). Revisa la Pestaña 2 para ver el choque 2026.`,
    92,
    1082,
    518,
    26,
    2
  );

  // Sello rotado en zona derecha despejada (sin montar texto)
  ctx.save();
  ctx.translate(816, 1037);
  ctx.rotate((-5 * Math.PI) / 180);

  drawRoundedRect(ctx, -162, -48, 324, 96, 8);
  ctx.fillStyle = "#fdf3ee";
  ctx.fill();
  ctx.strokeStyle = "#9a3219";
  ctx.lineWidth = 3;
  ctx.stroke();

  drawRoundedRect(ctx, -154, -40, 308, 80, 5);
  ctx.strokeStyle = "#9a3219";
  ctx.lineWidth = 1.2;
  ctx.stroke();

  ctx.fillStyle = "#9a3219";
  ctx.textAlign = "center";
  ctx.font = '700 13px "JetBrains Mono", ui-monospace, Menlo, monospace';
  ctx.fillText("VERIFICADO CON MICRODATOS DANE", 0, -10);
  ctx.font = '700 19px "JetBrains Mono", ui-monospace, Menlo, monospace';
  ctx.fillText("NO INCLUYE PALANCA", 0, 22);
  ctx.restore();

  // 7. Pie institucional con URL pública
  ctx.fillStyle = "#eff2ee";
  ctx.fillRect(22, 1152, W - 44, 176);
  ctx.strokeStyle = "#d7deda";
  ctx.lineWidth = 2;
  ctx.beginPath();
  ctx.moveTo(22, 1152);
  ctx.lineTo(W - 22, 1152);
  ctx.stroke();

  ctx.textAlign = "left";
  ctx.fillStyle = "#3c4d55";
  ctx.font = '400 18px "Public Sans", -apple-system, sans-serif';
  ctx.fillText(
    "Promedios estructurales GEIH DANE 2025 (no predice casos individuales ni afirma causas).",
    64,
    1196
  );

  ctx.fillStyle = "#586a72";
  ctx.font = '400 17px "Public Sans", -apple-system, sans-serif';
  ctx.fillText("Consulta tu perfil anónimo y la auditoría SMMLV 2026 en:", 64, 1236);

  ctx.fillStyle = "#195872";
  ctx.font = '700 24px "JetBrains Mono", ui-monospace, Menlo, monospace';
  ctx.fillText(cleanUrlLabel, 64, 1284);

  return canvas.toDataURL("image/png");
}

export async function downloadShareCardPng(
  profile: ProfileRecord,
  oppositeSexProfile: ProfileRecord | undefined,
  metadata: OraculoMetadata
): Promise<void> {
  const dataUrl = await renderShareCardDataUrl(profile, oppositeSexProfile, metadata);
  const slug = `${profile.sexo}-${profile.grupo_edad}-${profile.nivel_edu}`
    .toLowerCase()
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/^-|-$/g, "");
  const link = document.createElement("a");
  link.href = dataUrl;
  link.download = `certificado-realidad-neiva-${slug}.png`;
  document.body.appendChild(link);
  link.click();
  document.body.removeChild(link);
}
