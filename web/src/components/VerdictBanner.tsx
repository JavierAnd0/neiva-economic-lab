import { Clock, FileWarning, ShieldAlert } from "lucide-react";
import { OraculoMetadata, ProfileRecord } from "../types";
import { buildProfileVerdict } from "../utils/verdictEngine";

interface VerdictBannerProps {
  profile: ProfileRecord;
  oppositeSexProfile: ProfileRecord | undefined;
  metadata: OraculoMetadata;
}

export function VerdictBanner({
  profile,
  oppositeSexProfile,
  metadata,
}: VerdictBannerProps) {
  const verdict = buildProfileVerdict(profile, oppositeSexProfile, metadata);

  return (
    <section
      className={`verdict-banner tone-${verdict.tone}`}
      aria-labelledby="verdict-headline"
    >
      <span className="verdict-kicker">{verdict.kicker}</span>
      <h2 id="verdict-headline" className="verdict-headline">
        {verdict.headline}
      </h2>
      <p className="verdict-summary">{verdict.summary}</p>

      <div className="verdict-bullets">
        <div className="verdict-bullet">
          <ShieldAlert size={16} strokeWidth={1.9} aria-hidden="true" />
          <span>{verdict.bullets.informalidad}</span>
        </div>
        <div className="verdict-bullet">
          <FileWarning size={16} strokeWidth={1.9} aria-hidden="true" />
          <span>{verdict.bullets.ops}</span>
        </div>
        <div className="verdict-bullet">
          <Clock size={16} strokeWidth={1.9} aria-hidden="true" />
          <span>{verdict.bullets.horas}</span>
        </div>
      </div>
    </section>
  );
}
