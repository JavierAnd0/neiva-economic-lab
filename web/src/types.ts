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
export type TabId = "oraculo" | "smmlv2026";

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

export interface RateDiffMetric {
  est_25: number;
  est_26: number;
  diff_pp: number;
  se_diff: number;
  ci_low: number;
  ci_high: number;
  z: number;
  p_val: number;
}

export interface PowerRateDiffMetric extends RateDiffMetric {
  boot_se_diff: number;
  mde_80_pp: number;
  has_sufficient_power: boolean;
}

export interface WageBootMetric {
  m25: number;
  m26: number;
  dpct: number;
  se_dpct: number;
  p_val: number;
  passthrough_pct: number;
  n25: number;
  n26: number;
}

export interface WageSegmentEntry extends WageBootMetric {
  id: string;
  label: string;
  short_label: string;
}

export interface DistStats {
  n: number;
  p25: number;
  p50: number;
  p75: number;
  mean: number;
}

export interface QuantRegModelEntry {
  id: string;
  label: string;
  beta: number;
  se: number;
  pct_effect: number;
  pct_ci_low: number;
  pct_ci_high: number;
  z: number;
  p_val: number;
  pseudo_r1: number;
  n_obs: number;
  n_clusters: number;
}

export interface KitagawaSegment {
  label: string;
  n25: number;
  n26: number;
  oci_25: number;
  oci_26: number;
  oci_dpct: number;
  share_25: number;
  share_26: number;
  share_dpp: number;
  inf_dane: RateDiffMetric;
  inf_ss: RateDiffMetric;
  med_25: number;
  med_26: number;
  med_dpct: number;
}

export interface KitagawaDecomp {
  total_diff_pp: number;
  intra_priv_pp: number;
  intra_pub_pp: number;
  recomb_pp: number;
  share_intra_priv_pct: number;
  share_intra_pub_pct: number;
  share_recomb_pct: number;
  sum_check_pp: number;
}

export interface PeerCity2026Entry {
  area: CityCode;
  name: string;
  label: string;
  is_neiva: boolean;
  is_outlier_indep_informal: boolean;
  td: RateDiffMetric;
  tgp: RateDiffMetric;
  to: RateDiffMetric;
  inf_dane: RateDiffMetric;
  ops: RateDiffMetric;
  inf_lt095: RateDiffMetric;
  wage_asal_formal: WageBootMetric;
  wage_asal_informal: WageBootMetric;
  wage_indep_informal: WageBootMetric;
}

export interface MujerTecnicaStratum {
  id: "total" | "jovenes_15_24" | "no_jovenes_25_mas";
  label: string;
  n_ft_25: number;
  n_ft_26: number;
  n_dsi_25: number;
  n_dsi_26: number;
  neff_dsi_25: number;
  neff_dsi_26: number;
  n_oci_25: number;
  n_oci_26: number;
  neff_oci_25: number;
  neff_oci_26: number;
  td: PowerRateDiffMetric;
  inf_dane: PowerRateDiffMetric;
  inf_ss: { diff_pp: number; p_val: number };
}

export interface ChoqueSmmlv2026Payload {
  metadata: {
    version: string;
    source: string;
    window: string;
    months: string[];
    smmlv_2025: number;
    smmlv_2026: number;
    smmlv_pct_change: number;
    variance_note: string;
    causal_disclaimer: string;
    power_rule: string;
  };
  neiva_macro: {
    td: RateDiffMetric;
    tgp: RateDiffMetric;
    to: RateDiffMetric;
    inf_dane: RateDiffMetric;
    inf_ss: RateDiffMetric;
    ops: RateDiffMetric;
    inf_lt095: RateDiffMetric;
    med_ing_25: number;
    med_ing_26: number;
    med_ing_dpct: number;
    mean_ing_25: number;
    mean_ing_26: number;
    mean_ing_dpct: number;
    oci_25: number;
    oci_26: number;
    clusters_25: number;
    clusters_26: number;
    quarters: Array<{
      id: string;
      label: string;
      td_25: number;
      td_26: number;
      td_dpp: number;
      inf_dane_25: number;
      inf_dane_26: number;
      inf_dane_dpp: number;
      ops_25: number;
      ops_26: number;
      med_ing_25: number;
      med_ing_26: number;
      med_ing_dpct: number;
    }>;
  };
  kitagawa: {
    segments: {
      total: KitagawaSegment;
      publico_ops: KitagawaSegment;
      privado_no_ops: KitagawaSegment;
      privado_ampliado_sens: KitagawaSegment;
    };
    decomposition_dane: KitagawaDecomp;
    decomposition_ss: KitagawaDecomp;
  };
  wage_fracture: {
    segments: WageSegmentEntry[];
    informal_indep_composition: {
      hourly_all: {
        y25: DistStats;
        y26: DistStats;
        dpct_p50: number;
        se_dpct: number;
        p_val: number;
      };
      hourly_pos: {
        y25: DistStats;
        y26: DistStats;
        dpct_p50: number;
        se_dpct: number;
        p_val: number;
      };
      hours_p6800: {
        p25_25: number;
        p50_25: number;
        p75_25: number;
        p25_26: number;
        p50_26: number;
        p75_26: number;
        mean_25: number;
        mean_26: number;
        mean_diff_p: number;
        lt_20h: RateDiffMetric;
        lt_40h: RateDiffMetric;
      };
      key_shifts: Array<RateDiffMetric & { label: string }>;
      quantreg_p50: QuantRegModelEntry[];
    };
  };
  peer_cities: PeerCity2026Entry[];
  mujer_tecnica: MujerTecnicaStratum[];
}
