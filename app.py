import gradio as gr
from openai import OpenAI

# ---------------------------------------------------------------------------
# Classification helpers
# ---------------------------------------------------------------------------

def classify_change(ndvi_delta, footprint_delta, vehicle_delta, clearing_ha, cloud_cover):
    """Heuristic classification of satellite change indicators."""
    scores = {
        "CONSTRUCTION": 0,
        "DEFORESTATION": 0,
        "INDUSTRIAL": 0,
        "MILITARY_BUILDUP": 0,
    }

    # NDVI decline → deforestation or clearing signal
    if ndvi_delta < -0.15:
        scores["DEFORESTATION"] += 2
        scores["CONSTRUCTION"] += 1
    elif ndvi_delta < -0.05:
        scores["DEFORESTATION"] += 1

    # Building footprint expansion
    if footprint_delta > 20000:
        scores["INDUSTRIAL"] += 2
        scores["CONSTRUCTION"] += 1
    elif footprint_delta > 5000:
        scores["CONSTRUCTION"] += 2
        scores["INDUSTRIAL"] += 1
    elif footprint_delta > 1000:
        scores["CONSTRUCTION"] += 1

    # Vehicle count increase
    if vehicle_delta > 40:
        scores["MILITARY_BUILDUP"] += 2
        scores["INDUSTRIAL"] += 1
    elif vehicle_delta > 15:
        scores["MILITARY_BUILDUP"] += 1
        scores["CONSTRUCTION"] += 1
    elif vehicle_delta > 5:
        scores["CONSTRUCTION"] += 1

    # Land clearing
    if clearing_ha > 10:
        scores["DEFORESTATION"] += 2
    elif clearing_ha > 3:
        scores["DEFORESTATION"] += 1

    # Pick highest scoring
    classification = max(scores, key=lambda k: scores[k])
    top_score = scores[classification]

    # Confidence
    indicator_count = sum(1 for v in [
        abs(ndvi_delta) > 0.05,
        abs(footprint_delta) > 1000,
        abs(vehicle_delta) > 5,
        clearing_ha > 1,
    ] if v)

    if top_score >= 4 and indicator_count >= 3 and cloud_cover < 30:
        confidence = "HIGH"
    elif top_score >= 2 and indicator_count >= 2 and cloud_cover < 60:
        confidence = "MEDIUM"
    else:
        confidence = "LOW"

    return classification, confidence


CONF_STYLES = {
    "HIGH": {
        "bg": "rgba(239,68,68,0.18)",
        "border": "#ef4444",
        "badge_bg": "rgba(239,68,68,0.35)",
        "badge_color": "#fca5a5",
        "title_color": "#fca5a5",
        "icon": "🔴",
    },
    "MEDIUM": {
        "bg": "rgba(234,179,8,0.18)",
        "border": "#eab308",
        "badge_bg": "rgba(234,179,8,0.30)",
        "badge_color": "#fde047",
        "title_color": "#fde047",
        "icon": "🟡",
    },
    "LOW": {
        "bg": "rgba(59,130,246,0.18)",
        "border": "#3b82f6",
        "badge_bg": "rgba(59,130,246,0.30)",
        "badge_color": "#93c5fd",
        "title_color": "#93c5fd",
        "icon": "🔵",
    },
}

CLASS_COLORS = {
    "CONSTRUCTION": "#fdba74",
    "DEFORESTATION": "#86efac",
    "INDUSTRIAL": "#c4b5fd",
    "MILITARY_BUILDUP": "#fca5a5",
}


def build_site_card(target, coords, scene_id, cloud_cover,
                    ndvi_delta, footprint_delta, vehicle_delta, clearing_ha,
                    classification, confidence, summary, findings):
    s = CONF_STYLES[confidence]
    cls_color = CLASS_COLORS.get(classification, "#e2e8f0")

    delta_sign = lambda v: f"+{v}" if v > 0 else str(v)

    metrics_html = f"""
    <div style="display:grid;grid-template-columns:repeat(4,1fr);gap:10px;margin:14px 0;">
      {''.join([
        f'<div style="background:rgba(255,255,255,0.06);border-radius:8px;padding:10px 12px;text-align:center;">'
        f'<div style="font-size:11px;color:#94a3b8;text-transform:uppercase;letter-spacing:.05em;">{label}</div>'
        f'<div style="font-size:18px;font-weight:700;color:{color};margin-top:4px;">{value}</div>'
        f'<div style="font-size:10px;color:#64748b;">{unit}</div></div>'
        for label, value, unit, color in [
            ("NDVI Delta", f"{delta_sign(ndvi_delta)}", "index units", "#86efac" if ndvi_delta >= 0 else "#fca5a5"),
            ("Footprint Δ", f"{delta_sign(int(footprint_delta))}", "sqm", "#86efac" if footprint_delta <= 0 else "#fdba74"),
            ("Vehicle Δ", f"{delta_sign(int(vehicle_delta))}", "count", "#86efac" if vehicle_delta <= 0 else "#fca5a5"),
            ("Clearing", f"{clearing_ha:.1f}", "hectares", "#86efac" if clearing_ha == 0 else "#fca5a5"),
            ("Cloud Cover", f"{cloud_cover}%", "", "#86efac" if cloud_cover < 30 else "#fde047" if cloud_cover < 60 else "#fca5a5"),
            ("Scene ID", scene_id[:12], "", "#e2e8f0"),
            ("Coordinates", coords, "", "#94a3b8"),
            ("Classification", classification.replace("_"," "), "", cls_color),
        ]
      ])}
    </div>"""

    findings_items = "".join(
        f'<li style="color:#cbd5e1;margin-bottom:6px;">{f}</li>' for f in findings
    )

    return f"""
    <div style="background:{s['bg']};border:1px solid {s['border']};border-radius:14px;
                padding:20px 24px;margin-bottom:22px;font-family:'Inter',sans-serif;">
      <div style="display:flex;align-items:center;justify-content:space-between;margin-bottom:4px;">
        <h2 style="margin:0;font-size:20px;color:{s['title_color']};font-weight:700;">
          {s['icon']} {target}
        </h2>
        <div style="display:flex;gap:8px;align-items:center;">
          <span style="background:{s['badge_bg']};color:{s['badge_color']};border-radius:20px;
                       padding:4px 14px;font-size:12px;font-weight:600;border:1px solid {s['border']};">
            {confidence} CONFIDENCE
          </span>
          <span style="background:rgba(255,255,255,0.08);color:{cls_color};border-radius:20px;
                       padding:4px 14px;font-size:12px;font-weight:600;border:1px solid rgba(255,255,255,0.15);">
            {classification.replace('_',' ')}
          </span>
        </div>
      </div>
      <div style="height:1px;background:rgba(255,255,255,0.08);margin:12px 0;"></div>
      {metrics_html}
      <div style="display:grid;grid-template-columns:3fr 2fr;gap:14px;margin-top:4px;">
        <div style="background:rgba(0,0,0,0.25);border-left:3px solid {s['border']};
                    border-radius:0 8px 8px 0;padding:14px 16px;">
          <div style="font-size:11px;color:#94a3b8;text-transform:uppercase;letter-spacing:.05em;margin-bottom:6px;">
            Executive Summary
          </div>
          <div style="font-size:14px;color:#cbd5e1;line-height:1.6;">{summary}</div>
        </div>
        <div style="background:rgba(0,0,0,0.20);border-radius:8px;padding:14px 16px;">
          <div style="font-size:11px;color:#94a3b8;text-transform:uppercase;letter-spacing:.05em;margin-bottom:8px;">
            Key Findings
          </div>
          <ul style="margin:0;padding-left:16px;line-height:1.8;font-size:13px;">
            {findings_items}
          </ul>
        </div>
      </div>
    </div>"""


# ---------------------------------------------------------------------------
# Pre-computed demo scenarios
# ---------------------------------------------------------------------------

DEMO_SITES = [
    {
        "target": "Gwadar Port Expansion — Pakistan",
        "coords": "25.1216° N, 62.3254° E",
        "scene_id": "S2B_MSIL2A_20241103",
        "cloud_cover": 12,
        "ndvi_delta": -0.08,
        "footprint_delta": 34500,
        "vehicle_delta": 28,
        "clearing_ha": 6.2,
        "classification": "INDUSTRIAL",
        "confidence": "HIGH",
        "summary": (
            "Significant industrial expansion detected at Gwadar Port. Large-scale berth construction "
            "confirmed with multi-temporal SAR coherence loss. Crane and heavy equipment density "
            "increased by 28 units vs baseline. New warehousing complex approaching completion."
        ),
        "findings": [
            "34,500 sqm new building footprint — 3 warehouse structures",
            "28 additional heavy vehicles / cranes vs T-6 months baseline",
            "NDVI decline consistent with paved surface expansion",
            "6.2 ha coastal mangrove clearing detected",
            "Deep water berth extension ~420m confirmed via SAR",
        ],
    },
    {
        "target": "Amazon Deforestation — Para State, Brazil",
        "coords": "3.4653° S, 52.9785° W",
        "scene_id": "LC09_L2SP_22563_20241108",
        "cloud_cover": 28,
        "ndvi_delta": -0.31,
        "footprint_delta": -200,
        "vehicle_delta": 8,
        "clearing_ha": 18.4,
        "classification": "DEFORESTATION",
        "confidence": "HIGH",
        "summary": (
            "Rapid deforestation event detected across 18.4 hectares in Para State. "
            "Severe NDVI decline of -0.31 confirms canopy removal. Fire scar signatures present "
            "in SWIR band composite. Active logging road extension detected at eastern boundary."
        ),
        "findings": [
            "18.4 ha forest cleared — primary old-growth canopy loss",
            "NDVI decline of -0.31 exceeds 3-sigma threshold vs 5-year baseline",
            "Thermal anomalies detected — active burn scars in 3 locations",
            "1.2 km new logging road extension identified",
            "8 vehicle tracks consistent with logging equipment",
        ],
    },
    {
        "target": "Kabul Airport Construction — Afghanistan",
        "coords": "34.5609° N, 69.2101° E",
        "scene_id": "S2A_MSIL2A_20241115",
        "cloud_cover": 5,
        "ndvi_delta": -0.04,
        "footprint_delta": 9200,
        "vehicle_delta": 19,
        "clearing_ha": 2.1,
        "classification": "CONSTRUCTION",
        "confidence": "MEDIUM",
        "summary": (
            "Active construction activity at Kabul International Airport northern apron. "
            "New hardstand and taxiway expansion in progress. Equipment and material staging "
            "areas visible. Estimated 60-70% project completion based on footprint coverage."
        ),
        "findings": [
            "9,200 sqm new hardstand / taxiway paving",
            "19 additional construction vehicles vs T-3 month baseline",
            "Material staging area ~3,400 sqm on northern perimeter",
            "NDVI decline minor — surface hardening without significant vegetation loss",
            "Perimeter fencing extension ~680m detected",
        ],
    },
    {
        "target": "South China Sea — Spratly Island Atoll",
        "coords": "8.6436° N, 114.0897° E",
        "scene_id": "S2B_MSIL2A_20241120",
        "cloud_cover": 42,
        "ndvi_delta": 0.01,
        "footprint_delta": 1800,
        "vehicle_delta": 47,
        "clearing_ha": 0.0,
        "classification": "MILITARY_BUILDUP",
        "confidence": "MEDIUM",
        "summary": (
            "Elevated vehicle and equipment activity on artificial island facility. "
            "Vehicle count surge of +47 exceeds 2-sigma activity threshold. "
            "New structure footprint detected near runway apron. High cloud cover "
            "limits full assessment — recommend follow-up pass within 72 hours."
        ),
        "findings": [
            "47 additional vehicles / mobile assets vs 30-day average",
            "1,800 sqm new structure footprint near runway threshold",
            "Radar reflectors and antenna masts — 4 new installations",
            "Harbor activity elevated — 6 additional vessel berths occupied",
            "42% cloud cover degrades optical confidence — SAR correlation recommended",
        ],
    },
]


def render_demo_tab():
    html = ""
    for s in DEMO_SITES:
        html += build_site_card(
            s["target"], s["coords"], s["scene_id"], s["cloud_cover"],
            s["ndvi_delta"], s["footprint_delta"], s["vehicle_delta"], s["clearing_ha"],
            s["classification"], s["confidence"], s["summary"], s["findings"]
        )
    return html


# ---------------------------------------------------------------------------
# Live analysis
# ---------------------------------------------------------------------------

def run_live_analysis(target, lat, lon, ndvi_delta, footprint_delta,
                      vehicle_delta, clearing_ha, cloud_cover, api_key):
    if not api_key or not api_key.strip():
        return "<div style='color:#fca5a5;padding:20px;'>Please enter your OpenAI API key.</div>"

    classification, confidence = classify_change(
        ndvi_delta, footprint_delta, vehicle_delta, clearing_ha, cloud_cover
    )
    coords = f"{abs(lat):.4f}° {'N' if lat >= 0 else 'S'}, {abs(lon):.4f}° {'E' if lon >= 0 else 'W'}"
    scene_id = f"S2A_AUTO_{abs(int(lat*100))}_{abs(int(lon*100))}"

    try:
        client = OpenAI(api_key=api_key.strip())
        prompt = f"""You are a geospatial intelligence analyst. Write a concise executive summary (3-4 sentences)
and provide exactly 4 key bullet-point findings for the following satellite change detection report.

Target: {target}
Coordinates: {coords}
Change Indicators:
- NDVI Delta: {ndvi_delta:+.3f}
- Building Footprint Change: {footprint_delta:+,.0f} sqm
- Vehicle Count Delta: {vehicle_delta:+d}
- Land Clearing: {clearing_ha:.1f} hectares
- Cloud Cover: {cloud_cover}%
Classification: {classification}
Confidence: {confidence}

Respond in this exact format:
SUMMARY: [3-4 sentence executive summary]
FINDINGS:
- [finding 1]
- [finding 2]
- [finding 3]
- [finding 4]"""

        response = client.chat.completions.create(
            model="gpt-4o",
            messages=[{"role": "user", "content": prompt}],
            max_tokens=400,
            temperature=0.3,
        )
        content = response.choices[0].message.content.strip()

        # Parse response
        summary = ""
        findings = []
        lines = content.split("\n")
        in_findings = False
        for line in lines:
            line = line.strip()
            if line.startswith("SUMMARY:"):
                summary = line.replace("SUMMARY:", "").strip()
            elif line.startswith("FINDINGS:"):
                in_findings = True
            elif in_findings and line.startswith("-"):
                findings.append(line.lstrip("- ").strip())

        if not summary:
            summary = content[:300]
        if not findings:
            findings = ["Analysis complete — see summary for details."]

    except Exception as e:
        summary = f"AI analysis unavailable: {str(e)}"
        findings = ["Manual review recommended.", "Check API key and connectivity."]

    return build_site_card(
        target, coords, scene_id, cloud_cover,
        ndvi_delta, footprint_delta, vehicle_delta, clearing_ha,
        classification, confidence, summary, findings
    )


# ---------------------------------------------------------------------------
# How It Works tab
# ---------------------------------------------------------------------------

HOW_IT_WORKS_HTML = """
<div style="font-family:'Inter',sans-serif;color:#e2e8f0;max-width:860px;margin:0 auto;padding:8px;">

  <h2 style="color:#93c5fd;font-size:22px;margin-bottom:6px;">System Architecture</h2>
  <p style="color:#94a3b8;line-height:1.7;margin-bottom:20px;">
    The Satellite Change Detection Agent ingests multi-temporal imagery metadata, applies spectral and
    spatial change indicators, classifies the change type heuristically, and generates executive-level
    intelligence reports using GPT-4 — all orchestrated via an n8n automation workflow.
  </p>

  <div style="display:grid;grid-template-columns:1fr 1fr;gap:16px;margin-bottom:24px;">
    <div style="background:rgba(59,130,246,0.15);border:1px solid rgba(59,130,246,0.3);border-radius:12px;padding:18px;">
      <h3 style="color:#93c5fd;margin:0 0 10px;">Spectral Indicators</h3>
      <ul style="color:#cbd5e1;line-height:1.8;margin:0;padding-left:18px;">
        <li><span style="color:#86efac;">NDVI Delta</span> — vegetation health change</li>
        <li><span style="color:#86efac;">SWIR Band</span> — burn scar, bare soil</li>
        <li><span style="color:#86efac;">SAR Coherence</span> — surface disruption</li>
        <li><span style="color:#86efac;">Thermal</span> — industrial heat signatures</li>
      </ul>
    </div>
    <div style="background:rgba(99,102,241,0.15);border:1px solid rgba(99,102,241,0.3);border-radius:12px;padding:18px;">
      <h3 style="color:#a5b4fc;margin:0 0 10px;">Spatial Indicators</h3>
      <ul style="color:#cbd5e1;line-height:1.8;margin:0;padding-left:18px;">
        <li><span style="color:#c7d2fe;">Building Footprint</span> — structure change (sqm)</li>
        <li><span style="color:#c7d2fe;">Vehicle Count</span> — activity detection</li>
        <li><span style="color:#c7d2fe;">Road Network</span> — new access routes</li>
        <li><span style="color:#c7d2fe;">Land Clearing</span> — hectares disturbed</li>
      </ul>
    </div>
  </div>

  <div style="background:rgba(15,23,42,0.6);border:1px solid rgba(255,255,255,0.1);border-radius:12px;padding:18px;margin-bottom:20px;">
    <h3 style="color:#e2e8f0;margin:0 0 14px;">Change Classification Matrix</h3>
    <div style="display:grid;grid-template-columns:repeat(4,1fr);gap:10px;">
      <div style="background:rgba(253,186,116,0.15);border:1px solid rgba(253,186,116,0.35);border-radius:8px;padding:12px;text-align:center;">
        <div style="font-size:18px;">🏗️</div>
        <div style="color:#fdba74;font-weight:700;font-size:13px;margin:4px 0;">CONSTRUCTION</div>
        <div style="color:#94a3b8;font-size:11px;">Footprint + vehicle increase</div>
      </div>
      <div style="background:rgba(134,239,172,0.12);border:1px solid rgba(134,239,172,0.3);border-radius:8px;padding:12px;text-align:center;">
        <div style="font-size:18px;">🌳</div>
        <div style="color:#86efac;font-weight:700;font-size:13px;margin:4px 0;">DEFORESTATION</div>
        <div style="color:#94a3b8;font-size:11px;">NDVI decline + clearing</div>
      </div>
      <div style="background:rgba(196,181,253,0.12);border:1px solid rgba(196,181,253,0.3);border-radius:8px;padding:12px;text-align:center;">
        <div style="font-size:18px;">🏭</div>
        <div style="color:#c4b5fd;font-weight:700;font-size:13px;margin:4px 0;">INDUSTRIAL</div>
        <div style="color:#94a3b8;font-size:11px;">Large footprint + sustained activity</div>
      </div>
      <div style="background:rgba(239,68,68,0.12);border:1px solid rgba(239,68,68,0.3);border-radius:8px;padding:12px;text-align:center;">
        <div style="font-size:18px;">🪖</div>
        <div style="color:#fca5a5;font-weight:700;font-size:13px;margin:4px 0;">MILITARY</div>
        <div style="color:#94a3b8;font-size:11px;">Vehicle surge + hardening</div>
      </div>
    </div>
  </div>

  <div style="background:rgba(15,23,42,0.6);border:1px solid rgba(255,255,255,0.1);border-radius:12px;padding:18px;">
    <h3 style="color:#e2e8f0;margin:0 0 10px;">n8n Workflow Automation</h3>
    <p style="color:#94a3b8;line-height:1.7;margin:0 0 12px;">
      The backend n8n workflow ingests Planet/Sentinel-2 scene metadata via API webhooks,
      runs cloud-filter and change-threshold checks, triggers GPT-4 report generation,
      and dispatches alerts to analyst teams via Slack with full audit logging.
    </p>
    <a href="https://aravind5.app.n8n.cloud/workflow/PLACEHOLDER_SAT"
       style="display:inline-block;background:rgba(59,130,246,0.25);border:1px solid rgba(59,130,246,0.5);
              color:#93c5fd;text-decoration:none;padding:8px 18px;border-radius:8px;font-size:14px;">
      View n8n Workflow →
    </a>
  </div>

  <p style="color:#475569;font-size:12px;margin-top:20px;text-align:center;">
    For demonstration and research purposes. Sensor data is simulated for UI testing.
  </p>
</div>
"""

# ---------------------------------------------------------------------------
# Gradio UI
# ---------------------------------------------------------------------------

with gr.Blocks(theme=gr.themes.Soft(), title="Satellite Imagery Change Detection Agent") as demo:

    gr.HTML("""
    <div style="text-align:center;padding:24px 0 16px;font-family:'Inter',sans-serif;">
      <div style="font-size:48px;margin-bottom:8px;">🛰️</div>
      <h1 style="margin:0;font-size:28px;font-weight:800;
                 background:linear-gradient(135deg,#3b82f6,#6366f1);
                 -webkit-background-clip:text;-webkit-text-fill-color:transparent;">
        Satellite Imagery Change Detection Agent
      </h1>
      <p style="color:#94a3b8;margin:8px 0 0;font-size:15px;">
        Multi-temporal analysis · NDVI · Footprint delta · Vehicle detection · AI intel reports
      </p>
    </div>
    """)

    with gr.Tabs():

        # ── TAB 1: Live Demo ────────────────────────────────────────────────
        with gr.Tab("🛰️ Live Demo — 4 Target Sites"):
            gr.HTML("""
            <p style="color:#94a3b8;font-size:14px;margin:4px 0 16px;">
              Pre-computed intelligence reports for 4 real-world target types — no API key required.
            </p>""")
            demo_output = gr.HTML(value=render_demo_tab())

        # ── TAB 2: Live Analysis ────────────────────────────────────────────
        with gr.Tab("⚡ Live Analysis"):
            gr.HTML("""
            <p style="color:#94a3b8;font-size:14px;margin:4px 0 16px;">
              Enter site parameters and change indicators to generate an AI-powered intelligence report.
            </p>""")

            with gr.Row():
                with gr.Column(scale=1):
                    tgt_name = gr.Textbox(label="Target Site Name", value="Unnamed Facility")
                    lat_in = gr.Slider(-90.0, 90.0, value=25.12, step=0.0001, label="Latitude")
                    lon_in = gr.Slider(-180.0, 180.0, value=62.33, step=0.0001, label="Longitude")
                    ndvi_in = gr.Slider(-0.5, 0.5, value=-0.12, step=0.01, label="NDVI Delta")
                    fp_in = gr.Slider(-10000, 50000, value=8500, step=100,
                                      label="Building Footprint Change (sqm)")
                    veh_in = gr.Slider(-50, 100, value=22, step=1, label="Vehicle Count Delta")
                    clr_in = gr.Slider(0.0, 20.0, value=3.5, step=0.1, label="Land Clearing (hectares)")
                    cloud_in = gr.Slider(0, 100, value=15, step=1, label="Cloud Cover (%)")
                    api_key_in = gr.Textbox(type="password", label="OpenAI API Key",
                                            placeholder="sk-...")
                    submit_btn = gr.Button("Generate Intel Report", variant="primary")

                with gr.Column(scale=2):
                    live_output = gr.HTML(
                        value="<div style='color:#475569;padding:30px;text-align:center;font-size:15px;'>"
                              "Intelligence report will appear here after submission.</div>"
                    )

            submit_btn.click(
                fn=run_live_analysis,
                inputs=[tgt_name, lat_in, lon_in, ndvi_in, fp_in,
                        veh_in, clr_in, cloud_in, api_key_in],
                outputs=live_output,
            )

        # ── TAB 3: How It Works ─────────────────────────────────────────────
        with gr.Tab("📐 How It Works"):
            gr.HTML(HOW_IT_WORKS_HTML)

if __name__ == "__main__":
    demo.launch()
