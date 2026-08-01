import { icon } from "../icons.js";
import { riskClass } from "../utils.js";

export function renderRiskPanel(container, summary) {
  const r = summary.risk;
  container.innerHTML = `
    <div class="panel-title">Current read</div>
    <p class="panel-sub" style="margin-bottom:12px">Derived from the latest system-stock reading against the same thresholds <code>sql/01_cut_audit.sql</code> uses to band every historical event.</p>
    <span class="badge ${riskClass(r.label)}" style="font-size:.86rem;padding:6px 14px;margin-bottom:10px;display:inline-flex">${capitalize(r.label)} risk</span>
    <p style="font-size:.86rem;color:var(--text-dim);margin:8px 0 14px">${r.basis}.</p>
    <div class="stat-row">
      <div class="stat"><span class="stat-label">Low threshold</span><span class="stat-value" style="color:var(--risk-elevated)">&lt; ${summary.thresholds.low}%</span></div>
      <div class="stat"><span class="stat-label">Moderate band</span><span class="stat-value" style="color:var(--risk-moderate)">${summary.thresholds.low}–${summary.thresholds.moderate}%</span></div>
      <div class="stat"><span class="stat-label">High band</span><span class="stat-value" style="color:var(--risk-low)">&gt; ${summary.thresholds.moderate}%</span></div>
    </div>`;
}

export function renderPredictionPlaceholder(container) {
  container.innerHTML = `
    <div class="panel-title">Predictive panel</div>
    <div class="callout placeholder" style="margin-top:8px">
      <p><strong>Not available, deliberately.</strong> This project's own methodology note is explicit: eight audited
      events is not enough to fit a predictive model, and building one anyway would overclaim. The contribution here
      is <em>classification of causes</em> — scarcity, conveyance, precaution — not forecasting the next cut.</p>
      <p>What would change this: an RTI request or BMC press-archive pull to extend the event record past 2016,
      and a daily per-lake archive built forward from today (see README, "What I would do differently").</p>
    </div>`;
}

export function renderRecommendation(container) {
  container.innerHTML = `
    <div class="panel-title">Recommendation</div>
    <div class="callout" style="margin-top:8px">
      <p><strong>Publish a cause code with every supply-cut notice.</strong> Scarcity, conveyance, and precaution
      currently reach residents as one undifferentiated message. A shortage asks people to conserve; a broken weir
      gate asks them to wait; a precautionary buffer asks them to accept forecast risk. Conflating the three spends
      public trust for nothing and mis-targets household behaviour.</p>
    </div>`;
}

export function renderConfidencePanel(container, summary, validation) {
  const counts = Object.fromEntries((summary.confidence_counts || []).map((c) => [c.confidence, c.n]));
  const verified = counts.verified || 0;
  const reported = counts.reported || 0;
  const total = verified + reported || 1;
  const passCount = validation.filter((c) => c.status === "PASS").length;

  container.innerHTML = `
    <div class="panel-title">Data confidence</div>
    <p class="panel-sub">Every event is tagged by how it was sourced, and the database is checked on every build.</p>
    <div class="confidence-bar">
      <div class="confidence-seg verified" style="width:${(verified / total) * 100}%"></div>
      <div class="confidence-seg reported" style="width:${(reported / total) * 100}%"></div>
    </div>
    <div class="confidence-legend">
      <span><span class="sw" style="background:var(--accent)"></span>Verified (${verified})</span>
      <span><span class="sw" style="background:var(--surface-3)"></span>Reported (${reported})</span>
    </div>
    <div style="margin-top:16px;display:flex;align-items:center;gap:8px">
      <span class="badge risk-low">${icon("check")}${passCount}/${validation.length} checks pass</span>
      <span class="panel-sub" style="margin:0">Integrity checks run on every database build — see Methodology.</span>
    </div>`;
}

function capitalize(s) { return s ? s[0].toUpperCase() + s.slice(1) : "—"; }
