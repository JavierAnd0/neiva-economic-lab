export type SexoOption = "Hombre" | "Mujer";
export type EdadOption = "15-24" | "25-34" | "35-54" | "55+";
export type EduOption =
  | "Básica o menos"
  | "Media"
  | "Técnica/Tecnológica"
  | "Universitaria/Posgrado";
export type JefeOption = "No jefe" | "Jefe";
export type CityCode = "41" | "73" | "63" | "19" | "50" | "20";
export type PeerCityCode = "73" | "63" | "19" | "50" | "20";
export type ViewMode = "ciudadana" | "tecnica";

export interface CityMirrorEntry {
  td_prob: number;
  td_ci_low: number;
  td_ci_high: number;
  inf_dane_prob: number;
  ing_p50: number;
}

export interface ProfileRecord {
  sexo: SexoOption;
  grupo_edad: EdadOption;
  nivel_edu: EduOption;
  jefe_hogar: JefeOption;
  support_n_ft: number;
  support_n_oci: number;
  support_n_dsi: number;
  support_neff_dsi: number;
  support_flag: "directo" | "modelo_parametrico";
  td_prob: number;
  td_ci_low: number;
  td_ci_high: number;
  td_cve_pct: number;
  inf_dane_prob: number;
  inf_dane_ci_low: number;
  inf_dane_ci_high: number;
  inf_ss_prob: number;
  inf_ss_ci_low: number;
  inf_ss_ci_high: number;
  ops_prob: number;
  ops_ci_low: number;
  ops_ci_high: number;
  ing_p25: number;
  ing_p50: number;
  ing_p75: number;
  ing_p50_ci_low: number;
  ing_p50_ci_high: number;
  city_mirror: Record<CityCode, CityMirrorEntry>;
}

export interface CityBenchmark {
  area: PeerCityCode;
  ciudad: string;
  td_ame_pp: number;
  td_p: number;
  inf_ame_pp: number;
  inf_p: number;
  ing_p50_pct: number;
  ing_p50_p: number;
}

export interface OraculoMetadata {
  source: string;
  city: string;
  n_profiles: number;
  td_interaction_included: boolean;
  neiva_annual_td_pct: number;
  neiva_annual_inf_dane_pct: number;
  neiva_annual_ops_pct: number;
  smmlv_2025: number;
  precision_thresholds: {
    td_ci_width_pp: number;
    td_cve_pct: number;
    ing_p50_rel_width_pct: number;
  };
  structural_highlights: {
    informality_penalty_pct: { p25: number; p50: number; p75: number };
    ops_gross_diff_pct: { p25: number; p50: number; p75: number };
  };
  widest_ci_profiles: Array<{
    perfil: string;
    td_prob_pct: number;
    td_ci_width_pp: number;
    td_cve_pct: number;
  }>;
  causal_disclaimer: string;
  variance_note: string;
  informality_note: string;
}

export interface OraculoPayload {
  metadata: OraculoMetadata;
  city_benchmarks: CityBenchmark[];
  profiles: ProfileRecord[];
}

export const CITY_META: Record<CityCode, { name: string; dept: string }> = {
  "41": { name: "Neiva", dept: "Huila" },
  "73": { name: "Ibagué", dept: "Tolima" },
  "63": { name: "Armenia", dept: "Quindío" },
  "19": { name: "Popayán", dept: "Cauca" },
  "50": { name: "Villavicencio", dept: "Meta" },
  "20": { name: "Valledupar", dept: "Cesar" },
};
