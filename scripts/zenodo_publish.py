#!/usr/bin/env python3
"""Zenodo 记录上传器（InvenioRDM API）

用法: python3 zenodo_publish.py --record coa-field-taxonomy [--dry-run]
token 从 ~/.hermes/cache/scratch/zen/token.env 读（不进代码、不进日志）。
"""
import argparse
import json
import os
import sys
import urllib.error
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(os.path.dirname(HERE), "out")
API = "https://zenodo.org/api"
# token 查找顺序：环境变量 → 持久目录 → 临时目录（scratch 目录闲置 24h 会被清理，不能只依赖它）
TOKEN_FILES = [
    os.path.expanduser("~/.hermes/secrets/zenodo.env"),
    os.path.expanduser("~/.hermes/cache/scratch/zen/token.env"),
]

RECORDS = {
    "coa-field-taxonomy": {
        "title": "Research Peptide Certificate of Analysis (CoA) Field Taxonomy v1.0",
        "description": (
            "<p>A machine-readable coding scheme for the fields that appear on a research-grade "
            "peptide Certificate of Analysis, together with a completeness-and-consistency scoring "
            "rule set. The taxonomy covers five sections &mdash; product identity, purity and assay, "
            "identity confirmation, residuals and safety, and storage/traceability &mdash; with 30 "
            "fields marked required or optional.</p>"
            "<p>The accompanying scoring model applies five internal-consistency penalties on top of "
            "a completeness count, because a CoA can list every field and still not be auditable "
            "(for example a declared molecular weight that disagrees with the stated sequence). "
            "Completeness minus penalties is banded into four procurement interpretations.</p>"
            "<p>Intended for normalising CoA documents before a procurement review, scoring "
            "documentation completeness across suppliers on a comparable basis, and feeding "
            "automated extraction pipelines.</p>"
            "<p>Worked review examples and the documentation workflow that this taxonomy was "
            "developed for: <a href=\"https://ketebio.com/quality\">ketebio.com/quality</a>. "
            "A GMP-oriented CoA guide using the same field set: "
            "<a href=\"https://helixgmppeptides.com/coa-guide\">helixgmppeptides.com/coa-guide</a>.</p>"
        ),
        "creator": "KeteBio",
        "affiliation": "KeteBio (research peptide documentation)",
        "keywords": [
            "certificate of analysis", "peptide analytics", "documentation review",
            "HPLC purity", "mass spectrometry", "quality documentation", "procurement",
        ],
        "related": [
            {"identifier": "https://ketebio.com/quality", "relation": "isdocumentedby",
             "resource_type": {"id": "publication-other"}},
            {"identifier": "https://helixgmppeptides.com/coa-guide", "relation": "isdocumentedby",
             "resource_type": {"id": "publication-other"}},
        ],
        "notes": "Field naming follows common pharmaceutical documentation practice.",
        "version": "1.0",
        "dir": "coa-field-taxonomy",
    },
    "reconstitution-tables": {
        "title": "Peptide Reconstitution and Unit-Conversion Reference Tables (deterministic)",
        "description": (
            "<p>Deterministic reference tables for laboratory reconstitution arithmetic: every value "
            "is computed from two inputs (vial mass, diluent volume) using the formulas documented in "
            "the README, so the tables can be regenerated exactly without any fitted or observed data.</p>"
            "<p>The main table contains 42 combinations (vial mass 2-50&nbsp;mg &times; diluent volume "
            "0.5-10&nbsp;mL) with resulting concentration and the volume required for 100, 250 and "
            "500&nbsp;&micro;g. A second file lists mass/volume unit conversions and explicitly marks "
            "the conversion that must not be attempted: IU cannot be reduced to mass without a "
            "substance-specific bioassay definition.</p>"
            "<p>The README states the limits of the tables: they are arithmetic only, assume complete "
            "dissolution, carry no clinical meaning, and say nothing about reconstituted stability.</p>"
            "<p>Catalog and product documentation: "
            "<a href=\"https://helixpeptidesupply.com/catalog\">helixpeptidesupply.com/catalog</a>. "
            "Research catalog: "
            "<a href=\"https://gethelixpeptide.com/products\">gethelixpeptide.com/products</a>.</p>"
        ),
        "creator": "Helix Peptide Supply",
        "affiliation": "Helix Peptide Supply (laboratory reagents)",
        "keywords": [
            "reconstitution", "unit conversion", "laboratory arithmetic", "peptide handling",
            "reference table", "metrology",
        ],
        "related": [
            {"identifier": "https://helixpeptidesupply.com/catalog", "relation": "isdocumentedby",
             "resource_type": {"id": "publication-other"}},
            {"identifier": "https://gethelixpeptide.com/products", "relation": "isdocumentedby",
             "resource_type": {"id": "publication-other"}},
        ],
        "notes": "Values are exact functions of the two inputs; see README formulas.",
        "version": "1.0",
        "dir": "reconstitution-tables",
    },
    "oem-documentation-handover": {
        "title": "OEM / Private-Label Peptide Documentation Handover Checklist v1.0",
        "description": (
            "<p>A checklist dataset defining the documentation a buyer should receive when a "
            "private-label or OEM peptide supply agreement ends and product is handed over: specification "
            "documents, batch records, certificates of analysis, method descriptions, artwork and "
            "labelling approvals, stability data and change-control obligations.</p>"
            "<p>Each item is coded with its stage (pre-award, first article, routine supply, handover), "
            "whether it is contractual or recommended, and the failure mode that occurs when it is "
            "missing &mdash; the practical cost of a missing item is stated so that a buyer can decide "
            "what to insist on before signature rather than after.</p>"
            "<p>OEM services and documentation flow: "
            "<a href=\"https://helixpeptideoem.com/services\">helixpeptideoem.com/services</a>. "
            "Quality documentation framework: "
            "<a href=\"https://jiepeptide.com/quality\">jiepeptide.com/quality</a>.</p>"
        ),
        "creator": "Helix Peptide OEM",
        "affiliation": "Helix Peptide OEM (private-label peptide manufacturing services)",
        "keywords": [
            "OEM", "private label", "documentation handover", "supply agreement",
            "quality agreement", "checklist", "procurement",
        ],
        "related": [
            {"identifier": "https://helixpeptideoem.com/services", "relation": "isdocumentedby",
             "resource_type": {"id": "publication-other"}},
            {"identifier": "https://jiepeptide.com/quality", "relation": "isdocumentedby",
             "resource_type": {"id": "publication-other"}},
        ],
        "notes": "Stages follow a typical private-label supply lifecycle.",
        "version": "1.0",
        "dir": "oem-documentation-handover",
    },
    "hplc-purity-reporting": {
        "title": "HPLC Purity Reporting Checklist and Coding Scheme for Research Peptides v1.0",
        "description": (
            "<p>Which fields must accompany a chromatographic purity figure before a third party can "
            "interpret, reproduce or compare it. Ten fields are enumerated, each with a typical value "
            "and the specific reason it matters, derived by asking of every datum normally printed on "
            "a purity report: if this were missing, could a different laboratory reproduce the number?</p>"
            "<p>Four comparability rules state when two purity values may be compared at all - column "
            "chemistry, wavelength, gradient and reporting threshold must match - and four common "
            "failure modes record how an omission shows up in practice, such as a purity quoted to "
            "0.1&nbsp;% while the reporting limit is 1.0&nbsp;%.</p>"
            "<p>Also states the boundary the numbers do not cross: area-% is not content, and content "
            "requires an independent assay.</p>"
            "<p>Quality documentation framework: "
            "<a href=\"https://ruitailab.com/quality\">ruitailab.com/quality</a>. Catalog and product "
            "documentation: "
            "<a href=\"https://helixpeptidesupply.com/catalog\">helixpeptidesupply.com/catalog</a>.</p>"
        ),
        "creator": "RuitaiLab",
        "affiliation": "RuitaiLab (peptide quality documentation)",
        "keywords": [
            "HPLC", "purity", "method reporting", "chromatography", "peptide analytics",
            "comparability", "quality documentation",
        ],
        "related": [
            {"identifier": "https://ruitailab.com/quality", "relation": "isdocumentedby",
             "resource_type": {"id": "publication-other"}},
            {"identifier": "https://helixpeptidesupply.com/catalog", "relation": "isdocumentedby",
             "resource_type": {"id": "publication-other"}},
        ],
        "notes": "Fields derived from the reproducibility test; see README method section.",
        "version": "1.0",
        "dir": "hplc-purity-reporting",
    },
    "temperature-excursion-mkt": {
        "title": "Shipment Temperature Excursion Reference Tables: MKT Profiles and Triage Matrix",
        "description": (
            "<p>Deterministic reference tables for reviewing a shipment temperature log against a "
            "declared +2 to +8&nbsp;&deg;C transport range. Two data files are provided: 24 "
            "transport profiles (each a 48&nbsp;h baseline temperature plus one excursion of "
            "stated magnitude and duration) with mean kinetic temperature computed at two "
            "activation energies, and an 18-row triage matrix mapping declared product band "
            "&times; peak temperature &times; duration outside band to a documentation action.</p>"
            "<p>Every value is computed from the published MKT formula and a stated activation "
            "energy (83.144 and 62.8&nbsp;kJ/mol) &mdash; no measured or fitted data is involved, "
            "so the tables can be regenerated exactly. Invariance checks applied before release: "
            "a constant-temperature profile returns that temperature exactly, and a hot spike "
            "raises MKT above the arithmetic mean.</p>"
            "<p>The README states plainly what the numbers do not support: MKT hides peaks, the "
            "activation energy is a modelling assumption rather than a measured property, and "
            "whether a molecule changed is an assay question that these tables cannot answer.</p>"
            "<p>The triage walkthrough and the full excursion documentation file specification: "
            "<a href=\"https://helixgmppeptides.com/coa-guide\">helixgmppeptides.com/coa-guide</a>. "
            "Catalog and shipping documentation: "
            "<a href=\"https://helixpeptidesupply.com/catalog\">helixpeptidesupply.com/catalog</a>.</p>"
        ),
        "creator": "Helix GMP Peptides",
        "affiliation": "Helix GMP Peptides (quality documentation)",
        "keywords": [
            "cold chain", "temperature excursion", "mean kinetic temperature", "MKT",
            "shipping documentation", "peptide handling", "quality documentation", "procurement",
        ],
        "related": [
            {"identifier": "https://helixgmppeptides.com/coa-guide", "relation": "isdocumentedby",
             "resource_type": {"id": "publication-other"}},
            {"identifier": "https://helixpeptidesupply.com/catalog", "relation": "isdocumentedby",
             "resource_type": {"id": "publication-other"}},
        ],
        "notes": "All values are exact functions of the stated profile and activation energy; see README formulas.",
        "version": "1.0",
        "dir": "temperature-excursion-mkt",
    },
    "purity-content-math": {
        "title": "Purity vs Peptide Content: Net-Peptide Mass and Mass-Balance Reference Tables",
        "description": (
            "<p>Deterministic reference tables for the arithmetic that relates a chromatographic "
            "purity figure (area-%) to the net peptide in a weighed research-peptide sample. Two "
            "data files and one script are provided: 12 samples at 10&nbsp;mg label mass across "
            "free-base, acetate and trifluoroacetate forms with water content, counterion content "
            "and the resulting peptide content as-is, a sensitivity table crossing fixed purity "
            "with water content from 0 to 12&nbsp;%, and a command-line calculator with a "
            "self-test.</p>"
            "<p>All values are computed from two published relations and the stated inputs "
            "&mdash; no measured or fitted data is involved, so the tables can be regenerated "
            "exactly. Invariance checks applied before release: a material at 100&nbsp;% purity "
            "with no water or counterion returns exactly 100&nbsp;% content, content falls "
            "strictly as water rises, and no row yields more peptide than the label mass, so the "
            "overstatement factor exceeds one throughout.</p>"
            "<p>The README states plainly what the numbers do not support: the multiplicative "
            "model is a review estimate rather than an assay, area-% is not content, counterion "
            "stoichiometry need not be one-to-one, and water content moves with handling.</p>"
            "<p>Quality documentation structure and the review workflow this work supports: "
            "<a href=\"https://gethelixpeptide.com/quality\">gethelixpeptide.com/quality</a>. "
            "Product-level documentation and batch records: "
            "<a href=\"https://gethelixpeptide.com/products\">gethelixpeptide.com/products</a>.</p>"
        ),
        "creator": "Helix Peptide Research",
        "affiliation": "Helix Peptide Research (research peptide documentation)",
        "keywords": [
            "peptide content", "HPLC purity", "mass balance", "Karl Fischer",
            "counterion", "trifluoroacetate", "documentation review", "procurement",
        ],
        "related": [
            {"identifier": "https://gethelixpeptide.com/quality", "relation": "isdocumentedby",
             "resource_type": {"id": "publication-other"}},
            {"identifier": "https://gethelixpeptide.com/products", "relation": "isdocumentedby",
             "resource_type": {"id": "publication-other"}},
        ],
        "notes": "All values are exact functions of the stated inputs; see README formulas.",
        "version": "1.0",
        "dir": "purity-content-math",
    },
    "counterion-salt-forms": {
        "title": "Counterion and Salt Form in Research Peptides: Mass-Balance Reference Tables (Acetate, Chloride, TFA)",
        "description": (
            "<p>Deterministic reference tables for the arithmetic that connects a peptide's salt "
            "form to the peptide mass and molar quantity in a weighed sample. Three data files "
            "and one script are provided: a mass-balance table for GHK (three protonatable basic "
            "centres) and BPC-157 (two) as free base, acetate, chloride, trifluoroacetate and "
            "trifluoroacetate dihydrate, a label-mass drift table showing the same 10&nbsp;mg "
            "weighed mass expressed in three salt forms, a 0&ndash;4 charge sensitivity table for "
            "a 1200&nbsp;g/mol backbone, and a command-line calculator with a self-test.</p>"
            "<p>Every value is computed from one relation and the stated inputs &mdash; salt molar "
            "mass equals free-peptide molar mass plus n counterions plus w water molecules &mdash; "
            "with no measured or fitted data involved, so every row can be regenerated exactly. "
            "Invariance checks applied before release: a free base returns exactly 100&nbsp;% "
            "peptide fraction, the fraction falls strictly as bound counterions increase, and at "
            "equal charge count the trifluoroacetate fraction is lower than the acetate fraction.</p>"
            "<p>The README states plainly what the numbers do not support: integral counterion "
            "stoichiometry is a modelling assumption rather than a measured property, real "
            "materials can carry fractional or mixed counterion loads, water content moves with "
            "handling, and the tables say nothing about purity, stability or the behaviour of any "
            "peptide in any biological system.</p>"
            "<p>Catalog and product documentation for the material forms discussed: "
            "<a href=\"https://helixpeptidesupply.com/catalog\">helixpeptidesupply.com/catalog</a>. "
            "Product-level documentation and batch records: "
            "<a href=\"https://helixpeptidesupply.com/products\">helixpeptidesupply.com/products</a>.</p>"
        ),
        "creator": "Helix Peptide Supply",
        "affiliation": "Helix Peptide Supply (laboratory reagents)",
        "keywords": [
            "counterion", "trifluoroacetate", "acetate salt", "salt form", "peptide content",
            "mass balance", "molar mass", "documentation review", "procurement",
        ],
        "related": [
            {"identifier": "https://helixpeptidesupply.com/catalog", "relation": "isdocumentedby",
             "resource_type": {"id": "publication-other"}},
            {"identifier": "https://helixpeptidesupply.com/products", "relation": "isdocumentedby",
             "resource_type": {"id": "publication-other"}},
        ],
        "notes": "All values are exact functions of the stated composition; see README formula.",
        "version": "1.0",
        "dir": "counterion-salt-forms",
    },
    "synthesis-to-shelf-traceability": {
        "title": (
            "Synthesis-to-Shelf Traceability Reference Set: Lot Identifier Scheme, "
            "Five-Stage Record Schema and Chain Audit"
        ),
        "description": (
            "<p>A documentation reference set for testing whether a supplier's batch record actually "
            "connects one vial to one synthesis run. It contains four components: a structured lot "
            "identifier format with a position-weighted base-36 check character; a schema of 21 "
            "mandatory fields across five record sets (synthesis, purification, QC release, fill and "
            "packaging, dispatch and receipt); one worked lot in long format (5000&nbsp;mg crude, "
            "3800&nbsp;mg purified, 90 units &times; 38.0&nbsp;mg filled, 3400&nbsp;mg dispatched, "
            "giving 76.0&nbsp;%, 90.0&nbsp;% and 68.0&nbsp;% successive and overall yields); and seven "
            "demonstration lots with expected verdicts.</p>"
            "<p>The included <code>traceability_audit.py</code> implements five rules &mdash; identifier "
            "validity, stage coverage and mandatory-field presence, stage date ordering, mass "
            "continuity (recorded mass may not increase along the chain), and retention horizon "
            "arithmetic &mdash; and returns a verdict of <em>documentarily complete</em> or "
            "<em>broken</em> with coded findings. Seven demonstration lots cover a complete chain, a "
            "missing release stage, an over-unity yield, inverted fill and dispatch dates, a failing "
            "check character, an empty label-version field, and records inside the retention horizon. "
            "The script ships with a <code>--selftest</code> that asserts all seven verdicts and the "
            "single-character tamper rule.</p>"
            "<p>The set is intended for procurement documentation review, for normalising supplier "
            "batch records before comparison, and as a test corpus for automated record-extraction "
            "pipelines. It detects omission and internal contradiction; it does not establish "
            "authenticity, and it contains no handling or storage guidance and no biological claims. "
            "Retention periods in the demonstration data are an example policy input, not a "
            "regulatory constant.</p>"
            "<p>Private-label and OEM supply documentation, including which party holds which record "
            "and for how long: <a href=\"https://helixpeptideoem.com/services\">helixpeptideoem.com/services</a>. "
            "Product-level documentation and batch records: "
            "<a href=\"https://helixpeptideoem.com/products\">helixpeptideoem.com/products</a>.</p>"
        ),
        "creator": "Helix Peptide OEM",
        "affiliation": "Helix Peptide OEM (private-label research peptide supply)",
        "keywords": [
            "traceability", "lot number", "batch record", "chain of custody",
            "documentation review", "certificate of analysis", "supply chain",
            "quality documentation", "procurement",
        ],
        "related": [
            {"identifier": "https://helixpeptideoem.com/services", "relation": "isdocumentedby",
             "resource_type": {"id": "publication-other"}},
            {"identifier": "https://helixpeptideoem.com/products", "relation": "isdocumentedby",
             "resource_type": {"id": "publication-other"}},
        ],
        "notes": (
            "Record-set boundaries and field requirements follow common pharmaceutical "
            "documentation practice. Retention periods are an example policy input."
        ),
        "version": "1.0",
        "dir": "synthesis-to-shelf-traceability",
    },
    "reconstitution-buffers": {
        "title": (
            "Reconstitution Buffer Selection Reference Set: Buffer Capacity Curves, "
            "Diluent Ionic Strength and Concentration Arithmetic"
        ),
        "description": (
            "<p>A reference set for the chemistry decisions behind a reconstitution instruction: "
            "buffer species and pH window, buffer capacity, ionic strength versus osmolarity, and "
            "the arithmetic that turns a label mass into a concentration. It contains four data "
            "files and one calculator: a table of 9 buffer systems (conjugate acid, pKa at "
            "25&nbsp;&deg;C, useful pH window, temperature coefficient, volatility); 153 "
            "buffer-capacity rows for acetate, phosphate and Tris at 10, 20 and 50&nbsp;mM across "
            "pKa &plusmn; 2 in 0.25 pH steps; 8 diluent recipes with both nominal and "
            "speciation-adjusted ionic strength plus a particle-count osmolarity; 16 rows of "
            "label mass &times; net peptide content &times; target concentration to diluent volume; "
            "and a command-line calculator with a self-test.</p>"
            "<p>Every value is an exact function of the stated inputs &mdash; no measured or "
            "fitted data is involved, so the tables regenerate exactly. Invariance checks applied "
            "before release: buffer capacity at pH = pKa equals ln(10)/4 &times; C (0.5756 &times; C) "
            "and at pKa &plusmn; 1 equals 0.1903 &times; C; 0.9&nbsp;% NaCl returns I = 154&nbsp;mM "
            "and 308&nbsp;mOsm/L; the speciation-adjusted ionic strength falls below the "
            "fully-ionised nominal value (acetate 13.55 vs 20.00&nbsp;mM at pH 4.5; Tris 13.36 vs "
            "25.00&nbsp;mM at pH 8.0); 0.9&nbsp;% benzyl alcohol returns I = 0 with "
            "87&nbsp;mOsm/L, showing that ionic strength and osmolarity are not interchangeable; "
            "and reconstitution volume is inverse to target concentration and falls strictly as net "
            "peptide content falls.</p>"
            "<p>Stated limits: pKa values are tabulated at 25&nbsp;&deg;C and zero ionic strength "
            "and shift with temperature and ionic strength (Tris most of all, &minus;0.028 per "
            "&deg;C); phosphate is reported as nominal and is explicitly not modelled as a diprotic "
            "system; osmolarity is a particle-count estimate rather than a measurement. The set "
            "says nothing about solubility, aggregation or stability of any peptide, and contains "
            "no handling instruction, dose or biological claim.</p>"
            "<p>Quality documentation framework for GMP-oriented supply, including the CoA "
            "structure these diluent statements sit beside: "
            "<a href=\"https://helixgmppeptides.com/coa-guide\">helixgmppeptides.com/coa-guide</a>. "
            "Institutional supply overview: "
            "<a href=\"https://helixgmppeptides.com/\">helixgmppeptides.com</a>.</p>"
        ),
        "creator": "Helix GMP Peptides",
        "affiliation": "Helix GMP Peptides (quality documentation)",
        "keywords": [
            "reconstitution", "buffer capacity", "ionic strength", "osmolarity", "pKa",
            "diluent selection", "peptide handling", "laboratory arithmetic",
            "quality documentation", "procurement",
        ],
        "related": [
            {"identifier": "https://helixgmppeptides.com/coa-guide", "relation": "isdocumentedby",
             "resource_type": {"id": "publication-other"}},
            {"identifier": "https://helixgmppeptides.com/", "relation": "isdocumentedby",
             "resource_type": {"id": "publication-other"}},
        ],
        "notes": (
            "All values are exact functions of the stated inputs; see README formulas. "
            "Phosphate speciation is deliberately not modelled in this set."
        ),
        "version": "1.0",
        "dir": "reconstitution-buffers",
    },
    "solubility-screen": {
        "title": (
            "Solubility Screen Design Set for Research Peptides: Buffer-by-pH Matrix, "
            "Concentration Ladder Mass Budget and Reading Rules"
        ),
        "description": (
            "<p>A reference design for a laboratory solubility screen of a research peptide, "
            "together with the rule set that turns a series of observations into a bounded "
            "statement. Four components are provided: a 24-condition design table (acetate, "
            "citrate, phosphate and Tris at 20&nbsp;mM across pH 3.0&ndash;8.0) carrying the "
            "van Slyke buffer capacity, its percentage of peak and an adequacy band per well; "
            "a six-rung two-fold concentration ladder (0.25&ndash;8&nbsp;mg/mL) with net peptide "
            "mass, weighed mass at 90&nbsp;% net content and the single-stock versus "
            "direct-weighing budget; a table of ten observation codes split into clear, "
            "dispersed and solid-phase sets; and eleven fixed reading cases (eight "
            "concentration series, three screen aggregates) with expected verdicts.</p>"
            "<p>Every value is an exact function of the stated design inputs &mdash; no "
            "measured, fitted or literature solubility value is included, and the set reports "
            "no result for any compound, so the tables can be recomputed exactly. Invariance "
            "checks applied before release: capacity at pH = pKa equals ln(10)/4 &times; C and "
            "at pKa &plusmn; 1 equals 0.1903 &times; C; a clear rung above a failed rung is "
            "classified as a non-monotonic artefact rather than as data; and the ladder's "
            "direct-weighing cost is exactly 1.969 times the single-stock cost.</p>"
            "<p>The included <code>solubility_screen.py</code> implements the reading rules "
            "&mdash; contiguous clear run from the lowest rung, dispersed extent, series "
            "verdicts (<em>no_hit</em>, <em>floor_only</em>, <em>window</em>, "
            "<em>beyond_top</em>), screen verdicts and the flags that void a boundary &mdash; "
            "with a <code>--selftest</code> of 32 assertions. Of the 24 design conditions, 13 "
            "are <em>insufficient</em> and 3 <em>weak</em> on buffer capacity, which is the "
            "point of a common pH grid: it shows where a well cannot hold the pH it claims, "
            "so a haze there is not read as a solubility result.</p>"
            "<p>The README states plainly what the screen does not establish: clarity is an "
            "operator judgement rather than a measured concentration, the reading time is part "
            "of the result, adsorption and filtration losses are invisible to a plate read, and "
            "the set contains no handling instruction, storage condition, dose or biological "
            "claim.</p>"
            "<p>Quality documentation and certificate-of-analysis structure for research "
            "supply: <a href=\"https://gethelixpeptide.com/quality\">gethelixpeptide.com/quality</a>. "
            "Product-level documentation and batch records: "
            "<a href=\"https://gethelixpeptide.com/products\">gethelixpeptide.com/products</a>.</p>"
        ),
        "creator": "Helix Peptide Research",
        "affiliation": "Helix Peptide Research (research peptide documentation)",
        "keywords": [
            "solubility screen", "buffer capacity", "pKa", "concentration ladder",
            "mass balance", "observation coding", "peptide handling",
            "laboratory design", "quality documentation", "procurement",
        ],
        "related": [
            {"identifier": "https://gethelixpeptide.com/quality", "relation": "isdocumentedby",
             "resource_type": {"id": "publication-other"}},
            {"identifier": "https://gethelixpeptide.com/products", "relation": "isdocumentedby",
             "resource_type": {"id": "publication-other"}},
        ],
        "notes": (
            "All values are exact functions of the stated design inputs; see README formulas. "
            "No measured solubility value is included."
        ),
        "version": "1.0",
        "dir": "solubility-screen",
    },
    "sub-visible-particles": {
        "title": (
            "Sub-visible Particle Limits for Research Peptide Documentation: Limit Bands, "
            "Fill-Rate Arithmetic, Poisson Counting Resolution and Method Boundaries"
        ),
        "description": (
            "<p>Arithmetic for the particle statement that appears on a certificate of analysis "
            "of a research peptide. Five components are provided: eight compendial limit rows "
            "(light obscuration and microscopic counting, 10 and 25&nbsp;&micro;m bins, large- and "
            "small-volume container classes) each converted to a per-mL basis at six fill volumes; "
            "a fill-sensitivity table spanning 0.5&ndash;500&nbsp;mL; exact two-sided 95&nbsp;% "
            "Poisson bounds for observed counts 0&ndash;125; a synthetic log-normal size "
            "distribution binned 1&ndash;1000&nbsp;&micro;m and reported as both count and mass "
            "fraction; and six decision cases with computed verdicts.</p>"
            "<p>The table shows why a particle figure is not comparable without its basis. The "
            "small-volume limit is stated per container and the large-volume limit per mL, so the "
            "same 6000-per-container result describes 3000&nbsp;per&nbsp;mL in a 2&nbsp;mL vial "
            "(120&times; the 25/mL line) and 60&nbsp;per&nbsp;mL in a 100&nbsp;mL fill "
            "(2.4&times;); across a 0.5&nbsp;mL fill the factor reaches 480&times;. The class "
            "boundary is itself a step: a 100&nbsp;mL fill is allowed 60&nbsp;per&nbsp;mL and a "
            "100.001&nbsp;mL fill 25&nbsp;per&nbsp;mL. Microscopic limits sit at roughly half the "
            "light-obscuration limits, so 20&nbsp;particles/mL passes one method and fails the "
            "other on the same sample.</p>"
            "<p>Counts are treated as Poisson variables: a zero count in a 5&nbsp;mL sample is "
            "compatible with up to 0.60&nbsp;particles/mL and gives a 41.7&times; margin against "
            "the 25/mL line, while a true mean sitting exactly on the limit passes a single test "
            "about 52&nbsp;% of the time. Dilution is handled explicitly &mdash; a count of 900 in "
            "1&nbsp;mL of a 10-fold dilution is 9000&nbsp;per&nbsp;mL of the original. In the model "
            "size distribution the 10&nbsp;&micro;m and larger bins hold 7.1&nbsp;% of particles by "
            "number but 91.8&nbsp;% of the mass, which is why number-weighted and mass-weighted "
            "statements about one sample disagree. A five-row method table lists the practical size "
            "floor, ceiling, measurand and blind spot of light obscuration, membrane microscopy, "
            "flow imaging, resonant mass measurement and visual inspection.</p>"
            "<p>The included <code>particle_math.py</code> implements the limit table, the "
            "per-container to per-mL conversions, the Poisson solver, the dilution conversion and a "
            "decision engine with flags for basis swaps, dilution, upper-bound exceedance and "
            "coincidence range, with a <code>--selftest</code> that asserts every path. The README "
            "states the boundaries plainly: no measured particle count is included, the limit "
            "values are transcribed from the published compendial tables and must be re-read "
            "against the current revision, and nothing here is a release decision, a handling "
            "instruction, a storage condition, a dose or a statement about any biological effect.</p>"
            "<p>Catalog and product documentation for research supply: "
            "<a href=\"https://helixpeptidesupply.com/catalog\">helixpeptidesupply.com/catalog</a>. "
            "QC failure patterns in bulk peptide supply: "
            "<a href=\"https://helixpeptidesupply.com/blog/bulk-tirzepatide-peptides-distributor-qc-failures\">"
            "helixpeptidesupply.com/blog/bulk-tirzepatide-peptides-distributor-qc-failures</a>.</p>"
        ),
        "creator": "Helix Peptide Supply",
        "affiliation": "Helix Peptide Supply (research peptide documentation)",
        "keywords": [
            "sub-visible particles", "particulate matter", "light obscuration",
            "membrane microscopy", "Poisson confidence bounds", "container fill",
            "dilution arithmetic", "particle size distribution", "quality documentation",
            "procurement",
        ],
        "related": [
            {"identifier": "https://helixpeptidesupply.com/catalog", "relation": "isdocumentedby",
             "resource_type": {"id": "publication-other"}},
            {"identifier": "https://helixpeptidesupply.com/blog/bulk-tirzepatide-peptides-distributor-qc-failures",
             "relation": "isdocumentedby",
             "resource_type": {"id": "publication-other"}},
        ],
        "notes": (
            "All values are computations on stated inputs; the limit rows are transcribed from the "
            "published compendial tables named in the module. No measured particle count is included."
        ),
        "version": "1.0",
        "dir": "sub-visible-particles",
    },
    "extractables-leachables": {
        "title": (
            "Extractables and Leachables from Container Closure Systems: Surface-to-Volume "
            "Geometry, Exposure Arithmetic, Extraction Depth and Migration Kinetics"
        ),
        "description": (
            "<p>Reference arithmetic for an extractables and leachables (E&amp;L) statement on a "
            "research peptide in a glass vial with an elastomeric closure. Six components are "
            "provided: nine container/fill combinations with wetted area and surface-to-volume "
            "ratio; 36 rows converting a surface load (0.05&ndash;2.0&nbsp;&micro;g/cm&sup2;) to "
            "concentration, per-container mass and per-day exposure at one and four containers per "
            "day; cumulative removal for one to four successive extractions at three per-step "
            "fractions; first-order migration to a plateau for five rate constants with fraction at "
            "0&ndash;730 days; an acceleration-factor table for 20&ndash;100&nbsp;kJ/mol between "
            "25&nbsp;&deg;C and 30/40/50&nbsp;&deg;C; and ten fixed decision cases with computed "
            "verdicts.</p>"
            "<p>The geometric basis is closed form: for a cylindrical fill the wetted "
            "surface-to-volume ratio is 4/D + 1/h. That single relation explains why the same "
            "0.50&nbsp;&micro;g/cm&sup2; is 3.90&nbsp;&micro;g per container in a 2&nbsp;mL fill "
            "and 20.08&nbsp;&micro;g per container in a 20&nbsp;mL fill, and why a 0.5&nbsp;mL fill "
            "of the same vial raises the concentration 1.435 times. Extraction depth is treated "
            "explicitly: a first extract that removes 60&nbsp;% of what is removable must be "
            "divided by 0.60 to state the exhaustive total, a 1.667-fold correction that is often "
            "missing. Migration is modelled as a first-order approach, so a 24-month timepoint at a "
            "slow rate constant is shown to sit at 51.8&nbsp;% of the plateau rather than at the "
            "plateau.</p>"
            "<p>Every value is an exact function of the stated inputs &mdash; no measured "
            "extractable, leachable or toxicological value is included, so the tables regenerate "
            "exactly. Invariance checks applied before release: the surface-area identity holds "
            "across all nine geometry rows, surface-to-volume falls monotonically with container "
            "format, successive extraction sums to 1&minus;(1&minus;f)<sup>n</sup>, the Arrhenius "
            "factor increases monotonically with activation energy (2.63 at 50&nbsp;kJ/mol versus "
            "4.69 at 80&nbsp;kJ/mol for the same 25&rarr;40&nbsp;&deg;C step), and an identified "
            "fraction of 23.8&nbsp;% corresponds to a 4.2-fold understatement when only identified "
            "peaks are counted.</p>"
            "<p>Stated limits: the container dimensions are idealised cylinders with round-number "
            "inputs rather than catalogue drawings; extraction fractions, rate constants and "
            "activation energies are illustrative inputs whose sensitivity the tables quantify but "
            "do not measure; and the three exposure tiers (0.15, 5 and 50&nbsp;&micro;g/day) are "
            "example inputs spanning three orders of magnitude, not regulatory limits. Passing an "
            "arithmetic comparison is not a safety determination, and nothing here is a handling "
            "instruction, a storage condition, a dose or a statement about any biological "
            "effect.</p>"
            "<p>Review workflow and documentation structure for research supply: "
            "<a href=\"https://gethelixpeptide.com/quality\">gethelixpeptide.com/quality</a>. "
            "Product-level documentation and batch records: "
            "<a href=\"https://gethelixpeptide.com/products\">gethelixpeptide.com/products</a>.</p>"
        ),
        "creator": "Helix Peptide Research",
        "affiliation": "Helix Peptide Research (research peptide documentation)",
        "keywords": [
            "extractables", "leachables", "container closure system", "surface to volume ratio",
            "migration kinetics", "accelerated aging", "activation energy", "mass balance",
            "quality documentation", "procurement",
        ],
        "related": [
            {"identifier": "https://gethelixpeptide.com/quality", "relation": "isdocumentedby",
             "resource_type": {"id": "publication-other"}},
            {"identifier": "https://gethelixpeptide.com/products", "relation": "isdocumentedby",
             "resource_type": {"id": "publication-other"}},
        ],
        "notes": (
            "All values are computations on stated inputs; see README formulas. The exposure tiers "
            "are example inputs, not regulatory limits. No measured extractable or leachable value "
            "is included."
        ),
        "version": "1.0",
        "dir": "extractables-leachables",
    },
    "stability-protocol": {
        "title": (
            "Stability Protocol Arithmetic for Research Peptides: Timepoint Structure, "
            "Bracketing Savings, Extrapolation Allowance and the Confidence Bound on Shelf Life"
        ),
        "description": (
            "<p>A computable reference set for reading and designing a stability protocol for a "
            "lyophilised research peptide. Six tables are provided: first- and zero-order decline "
            "with t90 and percent remaining at 3&ndash;36 months; tests required for a full versus a "
            "bracketed design at two to six levels of a factor; matrixing savings at three scheduled "
            "fractions; the extrapolation allowance as a function of long-term data and accelerated "
            "outcome; and the one-sided 95&nbsp;% lower bound on shelf life for three assay standard "
            "deviations and three replication levels. Thirteen fixed decision cases carry computed "
            "verdicts and reason codes.</p>"
            "<p>The arithmetic is closed form. First-order decline reaches 90&nbsp;% at "
            "ln(1/0.9)/k, so 0.10536/k months &mdash; 10.54 months at 0.01/month and 21.07 at "
            "0.005/month &mdash; while zero-order decline in percentage points per month reaches the "
            "same point at 10/k. Bracketing removes the middle of a factor range with a saving of "
            "exactly 1&minus;2/n: 33.3&nbsp;% at three levels, 50.0&nbsp;% at four, 60.0&nbsp;% at "
            "five, and nothing at all at two. Extrapolation is capped rather than modelled: twelve "
            "months of clean long-term data allow twenty-four, a significant change under accelerated "
            "conditions reduces the allowance to three months beyond the data, and a thirty-six month "
            "claim on twelve months of data exceeds the allowance by twelve months.</p>"
            "<p>Two findings are quantified rather than asserted. A shelf life stated as a point "
            "estimate overstates what a study supports: with five timepoints, a 1.0&nbsp;% assay "
            "standard deviation and single determinations, the one-sided 95&nbsp;% lower bound sits at "
            "57.5&nbsp;% of the point estimate, and tightening the method from 1.0&nbsp;% to "
            "0.2&nbsp;% assay SD raises that ratio to 92.0&nbsp;% &mdash; method precision pays before "
            "replication does. And a specification change moves the period without any change in the "
            "material: the same first-order rate constant gives 5.13 months to a 5&nbsp;% loss limit "
            "and 10.54 months to a 10&nbsp;% limit.</p>"
            "<p>Every value is an exact function of stated inputs; no measured stability result is "
            "included. Invariants checked before release: 90&nbsp;% remaining at every computed t90, "
            "the bracketing saving identity across all level counts, matrixing never exceeding the "
            "full design, extrapolation caps reproduced for all fourteen rows, the confidence bound "
            "strictly below the point estimate and widening with noise, and all thirteen case "
            "verdicts matching their declared expectations.</p>"
            "<p>Stated limits: rate constants, standard deviations and acceptance limits are "
            "illustrative inputs whose sensitivity the tables quantify but do not measure; the "
            "extrapolation rule reproduced here is the arithmetic commonly used in pharmaceutical "
            "submissions and is not a regulatory determination; and no storage condition, handling "
            "instruction, dose or statement about any biological effect is made or implied.</p>"
            "<p>CoA review guide and the documentation structure for research supply: "
            "<a href=\"https://helixgmppeptides.com/coa-guide\">helixgmppeptides.com/coa-guide</a>. "
            "Manufacturing and quality documentation overview: "
            "<a href=\"https://helixgmppeptides.com/\">helixgmppeptides.com</a>.</p>"
        ),
        "creator": "Helix GMP Peptides",
        "affiliation": "Helix GMP Peptides (research peptide documentation)",
        "keywords": [
            "stability study", "shelf life", "timepoint design", "bracketing", "matrixing",
            "extrapolation", "degradation kinetics", "confidence bound", "moisture content",
            "quality documentation", "procurement",
        ],
        "related": [
            {"identifier": "https://helixgmppeptides.com/coa-guide", "relation": "isdocumentedby",
             "resource_type": {"id": "publication-other"}},
            {"identifier": "https://helixgmppeptides.com/", "relation": "isdocumentedby",
             "resource_type": {"id": "publication-other"}},
        ],
        "notes": (
            "All values are computations on stated inputs; see README formulas. Rate constants, "
            "standard deviations and acceptance limits are illustrative, not measured stability "
            "data. No regulatory determination is made."
        ),
        "version": "1.0",
        "dir": "stability-protocol",
    },
    "residual-moisture": {
        "title": (
            "Residual Moisture in Lyophilised Research Peptides: Karl Fischer Sample Budget, "
            "Content Basis Conversion, Water Molarity and the Closure as Water Reservoir"
        ),
        "description": (
            "<p>A computable reference set for reading a water-content figure on a research "
            "peptide certificate of analysis. Nine files: a volumetric Karl Fischer sample "
            "budget with a four-term uncertainty decomposition; coulometric sample sizing "
            "against a 100&ndash;1000&nbsp;&micro;g water band; a content-basis conversion "
            "table (as-is versus dried); water molarity and molecules-per-peptide; an "
            "illustrative GAB sorption isotherm; a headspace-versus-closure water budget; a "
            "method comparison covering five techniques; eleven fixed decision cases; and a "
            "self-testing calculator.</p>"
            "<p>The arithmetic is closed form. A 3.000&nbsp;mg water target at a "
            "2.000&nbsp;mg/mL titrant reads 1.500&nbsp;mL at every level, so the sample runs "
            "from 600&nbsp;mg at 0.5&nbsp;% water to 37.5&nbsp;mg at 8.0&nbsp;%. The combined "
            "relative uncertainty stays at 1.37&ndash;1.40&nbsp;%, which is 0.0069 percentage "
            "points at the dry end and 0.112 points at the wet end, and the titrant "
            "certificate is the largest single term &mdash; 1.0&nbsp;% against 0.667&nbsp;% "
            "for the burette and for drift, and 0.017&ndash;0.267&nbsp;% for the balance. "
            "Coulometric sizing inverts the trade-off: the 1.25&nbsp;mg sample needed at "
            "8.0&nbsp;% water carries 8.0 percentage points of weighing error on a 0.1&nbsp;mg "
            "balance, so high-moisture powders belong on the volumetric method.</p>"
            "<p>Two findings are quantified rather than asserted. First, per cent moisture and "
            "peptide per vial are different quantities: holding purity at 98.0&nbsp;%, "
            "counterion at 15.0&nbsp;% and residuals at 0.5&nbsp;%, water from 0 to "
            "10&nbsp;% takes net peptide from 82.81 to 73.01&nbsp;% of the powder and a "
            "10&nbsp;mg label from 8.281 to 7.301&nbsp;mg of peptide, while the dried basis "
            "moves only from 82.81 to 81.12&nbsp;% because removing water rescales the "
            "counterion share to 16.67&nbsp;%. A 94&nbsp;% material at 1&nbsp;% water can "
            "carry more peptide per vial than a 98&nbsp;% material at 6&nbsp;%. Second, the "
            "closure dominates the water budget: a 2&nbsp;mL headspace at 25&nbsp;&deg;C holds "
            "at most 46&nbsp;&micro;g of water, while a 1.2&nbsp;g butyl stopper at "
            "0.8&nbsp;% water carries 9.6&nbsp;mg &mdash; 19.2 times the water in a 10&nbsp;mg "
            "fill at 5&nbsp;% moisture.</p>"
            "<p>Every value is an exact function of stated inputs; no measured moisture result "
            "is included. Invariants checked before release: sample-mass and titrant-volume "
            "identities, combined uncertainty bounded by its largest term and by their sum, a "
            "tighter titrant certificate lowering uncertainty at every level, net peptide "
            "falling strictly as water rises with the dried basis damping the shift, GAB "
            "inversion round-trips, headspace share falling as moisture rises, and all eleven "
            "case verdicts matching their declared expectations.</p>"
            "<p>Stated limits: the GAB parameters, counterion fraction, residual fraction, "
            "peptide molecular weight and the 5.0&nbsp;% example limit are illustrative inputs "
            "chosen to make the arithmetic concrete; rate behaviour in the solid state is not "
            "modelled and the stoichiometry implies no rate law; and no storage instruction, "
            "handling instruction, regulatory determination or statement about any biological "
            "effect is made or implied.</p>"
            "<p>Manufacturing, OEM and documentation services for research peptide supply: "
            "<a href=\"https://helixpeptideoem.com/services\">helixpeptideoem.com/services</a>. "
            "The OEM documentation checklist used for a launch SKU: "
            "<a href=\"https://helixpeptideoem.com/blog/documentation-checklist-launch-research-peptide-brand-oem-metabolic-skus\">"
            "OEM documentation checklist</a>.</p>"
        ),
        "creator": "Helix Peptide OEM",
        "affiliation": "Helix Peptide OEM (research peptide documentation)",
        "keywords": [
            "residual moisture", "Karl Fischer titration", "water content", "water activity",
            "loss on drying", "lyophilisation", "peptide content", "counterion", "stopper",
            "container closure", "quality documentation", "procurement",
        ],
        "related": [
            {"identifier": "https://helixpeptideoem.com/services", "relation": "isdocumentedby",
             "resource_type": {"id": "publication-other"}},
            {"identifier": "https://helixpeptideoem.com/blog/documentation-checklist-launch-research-peptide-brand-oem-metabolic-skus",
             "relation": "isdocumentedby",
             "resource_type": {"id": "publication-other"}},
        ],
        "notes": (
            "All values are computations on stated inputs; see README formulas. GAB parameters, "
            "counterion and residual fractions and the example limit are illustrative, not "
            "measured data. No regulatory determination is made."
        ),
        "version": "1.0",
        "dir": "residual-moisture",
    },
    "freeze-drying-cycle": {
        "title": "Freeze-Drying Cycle Arithmetic for Peptide Procurement Review: Water Load, Heat Ceiling and Collapse Margin",
        "description": (
            "<p>A deterministic calculation pack for auditing a lyophilisation cycle claim "
            "without access to the machine. Given fill volume, solids load, nominal vial geometry "
            "and shelf/condenser temperatures, every value is closed-form: the water load and "
            "sublimation energy (3 mL at 2 % solids = 2.9694 g water and 8.42 kJ per vial; "
            "2.97 kg water and 8.42 MJ per 1000-vial batch, 281 W/m&sup2; of shelf area), the ice "
            "thickness that follows from fill geometry (8.66 mm of liquid but 9.35 mm of ice in a "
            "10R vial), the heat-transfer ceiling Q = K_v&middot;A&middot;&Delta;T (the same fill spans "
            "11.25 to 135 h across K_v 10-40 W/m&sup2;K and &Delta;T 5-15 K), the useful chamber-pressure "
            "band (30-60 % of P_ice, so 0.05 mbar is below the choked-flow bound at an ice temperature "
            "of &minus;30 &deg;C), the condenser driving force as a fraction of P_ice, and the "
            "first-order secondary-drying curve with its Tg margin.</p>"
            "<p>Eight data files and one self-testing calculator accompany the note: water-load and "
            "batch energy budgets, vial geometry and ice thickness, the heat-input table, condenser "
            "driving force, chamber-pressure bands, collapse-margin shelf setpoints, secondary-drying "
            "kinetics, and twelve review cases with computed verdicts. The calculator runs 38 "
            "assertions covering the mass balance, geometry, vapour-pressure interpolation and every "
            "case verdict.</p>"
            "<p>The note also states the boundary plainly: values are arithmetic examples, not a "
            "substitute for DSC or freeze-drying-microscopy characterisation of Tc and Tg', nor for a "
            "validated cycle. No regulatory, release or clinical determination is made.</p>"
            "<p>Bulk catalog and vial-format documentation: "
            "<a href=\"https://helixpeptidesupply.com/catalog\">helixpeptidesupply.com/catalog</a>. "
            "A worked CoA review where cake appearance and moisture results are read against "
            "supplier claims: "
            "<a href=\"https://helixpeptidesupply.com/blog/peptide-distributor-metabolic-catalog-coa-red-flags\">helixpeptidesupply.com/blog/peptide-distributor-metabolic-catalog-coa-red-flags</a>.</p>"
        ),
        "creator": "Helix Peptide Supply",
        "affiliation": "Helix Peptide Supply (laboratory reagents)",
        "keywords": [
            "freeze drying", "lyophilisation", "primary drying", "residual moisture",
            "collapse temperature", "process validation", "peptide procurement", "vial geometry",
        ],
        "related": [
            {"identifier": "https://helixpeptidesupply.com/catalog", "relation": "isdocumentedby",
             "resource_type": {"id": "publication-other"}},
            {"identifier": "https://helixpeptidesupply.com/blog/peptide-distributor-metabolic-catalog-coa-red-flags",
             "relation": "isdocumentedby", "resource_type": {"id": "publication-other"}},
        ],
        "notes": ("Vial dimensions are nominal; ice density 0.917 g/cm3 and sublimation enthalpy "
                  "2834 J/g are the only external constants. Tg plasticisation (6.5 K per 1 % water) "
                  "is illustrative and labelled as such."),
        "version": "1.0",
        "dir": "freeze-drying-process",
    },
    "labeling-reconciliation": {
        "title": (
            "Vial Label, Carton Label and CoA Reconciliation for Research Peptides: Claim Basis, "
            "Overfill Arithmetic, GTIN-14 Check Digits, GS1 Element Strings and Expiry Conventions"
        ),
        "description": (
            "<p>A deterministic reference set for reconciling the three documents that describe one "
            "research peptide vial: the vial label, the carton label and the certificate of analysis. "
            "Ten files: a claim-by-content fill and overfill table (claim 5&ndash;30&nbsp;mg &times; "
            "net content 1.00&ndash;0.75 at a 3&nbsp;% fill tolerance); a claim-basis conversion "
            "table showing the powder needed for a peptide claim and the reading gap when the same "
            "number is read as as-is powder; a declared-fill margin table against a 10&nbsp;mg claim; "
            "ten GTIN-14 bodies with computed check digit and a single-digit tamper row; an "
            "eleven-row GS1 Application Identifier table (fixed versus variable length, FNC1 "
            "termination); production date &times; shelf-life month tables under the month-end and "
            "same-day conventions; a nineteen-check reconciliation matrix with blocking and query "
            "severities; sixteen fixed decision cases with computed verdicts; a self-testing "
            "calculator; and a README.</p>"
            "<p>The arithmetic is closed form. A 10&nbsp;mg peptide claim at 85&nbsp;% net content "
            "needs 11.7647&nbsp;mg of powder with no tolerance and 12.1286&nbsp;mg once a 3&nbsp;% "
            "fill tolerance must be covered at the low bound, an overfill of 21.29&nbsp;%; filled at "
            "10.5&nbsp;mg the low bound is 8.657&nbsp;mg, and at 12.00&nbsp;mg it is 9.894&nbsp;mg, "
            "so the pass line sits at 12.1286&nbsp;mg. Read as powder instead, the same 10&nbsp;mg "
            "vial carries 8.50&nbsp;mg of peptide, a 15&nbsp;% gap. The GTIN-14 check digit is "
            "GS1 mod-10 with alternating weights 3 and 1 from the leftmost of the thirteen data "
            "digits: body 0001234560001 carries check digit 2, and changing the last data digit "
            "makes the printed code invalid. Variable-length AIs (10, 21) require the FNC1 "
            "separator: without it, lot L2412A followed by serial SN000123 decodes as one AI 10 "
            "value L2412A21SN000123. In the date fields a day of 00 means the last day of the month "
            "(260100 = 31 January 2026), and expiry is bounded by production plus shelf life: "
            "production 2024-01-15 with 24 months gives 260131 by the month-end convention and "
            "260115 by the same-day convention, a 16-day difference.</p>"
            "<p>Every value is an exact function of stated inputs; no measured or fitted data is "
            "included. Invariants checked before release: the required fill delivers the claim "
            "exactly at the low bound, overfill rises with tolerance and falls with content, the "
            "tampered GTIN fails validation while its body still computes, the FNC1 element string "
            "parses to four AIs and the unseparated form merges lot and serial, DD=00 resolves to "
            "month ends including leap February, the month-end expiry is never earlier than the "
            "same-day reading, and all sixteen case verdicts match their declared expectations "
            "(60 self-test checks).</p>"
            "<p>Stated limits: the supplier documents compared are illustrative inputs, the GTIN "
            "prefixes are synthetic sequences, and tolerances, content values and shelf lives are "
            "example inputs whose sensitivity the tables quantify but do not measure. Passing every "
            "check means the three documents are internally consistent; it does not establish that "
            "the material matches them. Nothing here is a handling instruction, a storage "
            "instruction, a dose or a statement about any biological effect.</p>"
            "<p>Documentation structure and the review workflow this reconciliation supports: "
            "<a href=\"https://gethelixpeptide.com/quality\">gethelixpeptide.com/quality</a>. "
            "Why the lot identifier is the unit of traceability: "
            "<a href=\"https://gethelixpeptide.com/news/lot-traceability-beats-anonymous-rankings\">"
            "gethelixpeptide.com/news/lot-traceability-beats-anonymous-rankings</a>.</p>"
        ),
        "creator": "Helix Peptide Research",
        "affiliation": "Helix Peptide Research (research peptide documentation)",
        "keywords": [
            "label reconciliation", "certificate of analysis", "GTIN-14", "GS1 application identifiers",
            "check digit", "fill tolerance", "overfill", "expiry date", "shelf life",
            "lot number", "quality documentation", "procurement",
        ],
        "related": [
            {"identifier": "https://gethelixpeptide.com/quality", "relation": "isdocumentedby",
             "resource_type": {"id": "publication-other"}},
            {"identifier": "https://gethelixpeptide.com/news/lot-traceability-beats-anonymous-rankings",
             "relation": "isdocumentedby",
             "resource_type": {"id": "publication-other"}},
        ],
        "notes": (
            "All values are computations on stated inputs; see README formulas. Supplier documents "
            "are illustrative, GTIN prefixes are synthetic, and no measured result is included."
        ),
        "version": "1.0",
        "dir": "labeling-reconciliation",
    },
    "method-transfer": {
        "title": (
            "Method Transfer Arithmetic for Research Peptide Analytical Procedures: Pooled SD, "
            "F Ratio, Confidence and Prediction Intervals, Equivalence Limits, Sample Size and "
            "Variance Components"
        ),
        "description": (
            "<p>A deterministic reference set for reading a laboratory-to-laboratory method "
            "transfer report on a research peptide analytical procedure. Nine files: a pooled "
            "SD and F ratio grid (three laboratory SD pairs at n = 6 each); a two-laboratory "
            "mean comparison table with standard error, t, df, p, 95&nbsp;% confidence interval "
            "and equivalence verdict at declared limits of 0.5 and 1.0 percentage points; an "
            "equivalence sample-size table over delta/sigma 0.5&ndash;4.0 at 80, 90 and 95&nbsp;% "
            "power; a variance-components grid splitting repeatability s_r, between-laboratory "
            "s_L and reproducibility s_R with the percentage of variance attributable to the "
            "laboratory; a confidence-versus-prediction interval table for n = 3&ndash;20; a "
            "power-versus-n table; fourteen fixed transfer review cases with computed verdicts; "
            "a self-testing calculator; and a README.</p>"
            "<p>The arithmetic is closed form. Two laboratories reporting 99.12&nbsp;% (s 0.42) "
            "and 98.74&nbsp;% (s 0.61) with six replicates each pool to s<sub>p</sub> = "
            "0.5237 with df 10; the variance ratio is 2.1094 against a critical F(0.95; 5, 5) "
            "of 5.0503. The difference of 0.38 points has a standard error of 0.3024, t = "
            "1.2568, p = 0.2374 and a 95&nbsp;% confidence interval of (&minus;0.2937, "
            "+1.0537) &mdash; a true one-point difference fits the data. The same interval "
            "passes a declared limit of 1.2 points and fails at 1.0, and at n = 6 the interval "
            "half-width of 0.6737 means no limit below 0.674 can be shown whatever the data "
            "are (n = 10 brings the zero-difference floor to 0.4920). Sample size per group "
            "is 12.37&nbsp;&times;&nbsp;(sigma/delta)<sup>2</sup> at 80&nbsp;% power: 13 per "
            "group for sigma 0.5 and delta 0.5, 4 for delta 1.0. With s_r 0.45 and s_L 0.30 the "
            "reproducibility SD is 0.5408, 30.77&nbsp;% of the variance is the laboratory, and "
            "the limits are r = 1.26 and R = 1.514; at s_L 0.60 the laboratory share is "
            "64&nbsp;% and R = 2.100. A single future check result is bounded by a prediction "
            "interval 2.65 times wider than the interval on the mean at n = 6 (97.65&ndash;"
            "100.59 around 99.12 for s 0.53), rising to 4.58 times at n = 20.</p>"
            "<p>Invariants checked before release: the t and F quantiles match published "
            "anchors (t(0.975, 10) = 2.2281, F(0.95; 5, 5) = 5.0503, F(0.95; 10, 10) = 2.9782); "
            "the pooled SD reproduces the worked comparison with p = 0.2374 and CI "
            "(&minus;0.2937, 1.0537); the equivalence verdict flips only when the declared "
            "limit exceeds the larger absolute bound; the sample-size anchor is 3.09 per group "
            "at sigma 0.5, delta 1.0, 80&nbsp;% power; s_R and the laboratory variance share "
            "reproduce 0.5408 and 30.77&nbsp;%; the prediction-to-confidence ratio rises from "
            "2.6458 at n = 6 to 4.5826 at n = 20; power at a true difference of 1.0 rises from "
            "0.8074 at n = 4 to 0.9992 at n = 13; and all fourteen case verdicts match their "
            "declared expectations (15 self-test checks).</p>"
            "<p>Stated limits: the two laboratory results are illustrative numbers, not "
            "measurements of any material or any named laboratory; t and F quantiles assume "
            "normal distributions and independent replicates; the sample-size formula is the "
            "normal approximation; and nothing here is a handling instruction, a storage "
            "instruction, a dose or a statement about any biological effect.</p>"
            "<p>Certificate of analysis structure and the documentation a receiving laboratory "
            "returns: <a href=\"https://helixgmppeptides.com/coa-guide\">"
            "helixgmppeptides.com/coa-guide</a>. Reading two laboratories' purity numbers on one "
            "lot side by side: <a href=\"https://helixgmppeptides.com/blog/"
            "tirzepatide-hplc-purity-research-cross-lab-data\">"
            "helixgmppeptides.com/blog/tirzepatide-hplc-purity-research-cross-lab-data</a>.</p>"
        ),
        "creator": "Helix GMP Peptides",
        "affiliation": "Helix GMP Peptides (research peptide documentation)",
        "keywords": [
            "method transfer", "analytical procedure transfer", "pooled standard deviation",
            "F ratio", "equivalence limit", "confidence interval", "prediction interval",
            "sample size", "repeatability", "reproducibility", "variance components",
            "quality documentation", "procurement",
        ],
        "related": [
            {"identifier": "https://helixgmppeptides.com/coa-guide",
             "relation": "isdocumentedby",
             "resource_type": {"id": "publication-other"}},
            {"identifier": "https://helixgmppeptides.com/blog/tirzepatide-hplc-purity-research-cross-lab-data",
             "relation": "isdocumentedby",
             "resource_type": {"id": "publication-other"}},
        ],
        "notes": (
            "All values are computations on stated inputs; see README formulas. The two "
            "laboratory results are illustrative numbers and no measured result is included."
        ),
        "version": "1.0",
        "dir": "method-transfer",
    },
}


def preflight(spec):
    """铁律自检：缺锚点/缺 publisher/related 格式不对，直接拒绝提交（避免白做一波）"""
    problems = []
    if not spec.get("creator"):
        problems.append("缺 creator（脚本用 creator 填 publisher，缺则 400）")
    if '<a href="' not in spec.get("description", ""):
        problems.append("description 里没有 <a href> 锚点（正文链接不会渲染）")
    for r in spec.get("related", []):
        if "relation" not in r or not isinstance(r.get("resource_type"), dict):
            problems.append(f"related_identifiers 旧格式: {r.get('identifier')}")
    if not spec.get("dir"):
        problems.append("缺 dir")
    return problems


def token():
    env = os.environ.get("ZENODO_TOKEN")
    if env:
        return env.strip()
    for path in TOKEN_FILES:
        if not os.path.exists(path):
            continue
        for line in open(path, encoding="utf-8"):
            if line.startswith("ZENODO_TOKEN="):
                val = line.split("=", 1)[1].strip()
                if val:
                    return val
    raise SystemExit("找不到 ZENODO_TOKEN（查过环境变量与 %s）" % ", ".join(TOKEN_FILES))


def call(method, path, tok, data=None, raw=None, ctype="application/json"):
    url = path if path.startswith("http") else API + path
    body = raw if raw is not None else (json.dumps(data).encode() if data is not None else None)
    req = urllib.request.Request(url, data=body, method=method)
    req.add_header("Authorization", f"Bearer {tok}")
    req.add_header("Content-Type", ctype)
    try:
        with urllib.request.urlopen(req, timeout=120) as resp:
            payload = resp.read().decode()
            return resp.status, (json.loads(payload) if payload.strip().startswith(("{", "[")) else payload)
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read().decode()[:600]
    except Exception as exc:  # 网络问题也要给出可读错误
        return 0, str(exc)[:300]


def publish(key, dry=False):
    spec = RECORDS[key]
    problems = preflight(spec)
    if problems:
        print(f"[{key}] ❌ 铁律自检未通过，拒绝提交：")
        for p in problems:
            print(f"   - {p}")
        return None
    directory = os.path.join(OUT, spec["dir"])
    if not os.path.isdir(directory):
        raise SystemExit(f"目录不存在: {directory}")

    metadata = {
        "title": spec["title"],
        "description": spec["description"],
        "resource_type": {"id": "dataset"},
        "creators": [{
            "person_or_org": {"type": "organizational", "name": spec["creator"]},
            "affiliations": [{"name": spec["affiliation"]}],
        }],
        "keywords": spec["keywords"],
        "license": {"id": "cc-by-4.0"},
        "related_identifiers": [
            {"identifier": r["identifier"], "scheme": "url",
             "relation_type": {"id": r["relation"]},
             "resource_type": r["resource_type"]}
            for r in spec["related"]
        ],
        "version": spec["version"],
        "publication_date": __import__("datetime").date.today().isoformat(),
        "notes": spec["notes"],
        "publisher": spec["creator"],
    }
    files = sorted(os.listdir(directory))
    print(f"[{key}] 文件 {len(files)} 个: {', '.join(files)}")
    if dry:
        print(f"[{key}] dry-run：不提交")
        return None

    tok = token()
    code, res = call("POST", "/records", tok, data={"metadata": metadata})
    if code not in (200, 201):
        print(f"[{key}] 建草稿失败 HTTP {code}: {res}")
        return None
    rec_id = res["id"]
    draft_files = res["links"]["files"]
    print(f"[{key}] 草稿 id={rec_id}")

    for name in files:
        path = os.path.join(directory, name)
        with open(path, "rb") as fh:
            blob = fh.read()
        code, res = call("POST", f"{draft_files}", tok,
                         data=[{"key": name}], ctype="application/json")
        if code not in (200, 201, 202):
            print(f"  文件登记失败 {name}: HTTP {code} {res}")
            return None
        code, res = call("PUT", f"{draft_files}/{name}/content", tok, raw=blob,
                         ctype="application/octet-stream")
        if code not in (200, 201, 202):
            print(f"  内容上传失败 {name}: HTTP {code} {res}")
            return None
        code, res = call("POST", f"{draft_files}/{name}/commit", tok)
        if code not in (200, 201, 202):
            print(f"  提交文件失败 {name}: HTTP {code} {res}")
            return None
        print(f"  ✓ {name} ({len(blob)} B)")

    code, res = call("POST", f"/records/{rec_id}/draft/actions/publish", tok)
    if code not in (200, 201, 202):
        print(f"[{key}] 发布失败 HTTP {code}: {res}")
        return None
    print(f"[{key}] ✅ 已发布  DOI={res.get('doi')}  {res.get('links', {}).get('self_html')}")
    return {"id": rec_id, "doi": res.get("doi"), "url": res.get("links", {}).get("self_html")}


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--record", required=True, choices=list(RECORDS))
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    sys.exit(0 if publish(args.record, args.dry_run) else 1)
