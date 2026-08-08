# GeoVision AI — World-Class Feature Roadmap

**Purpose**: This document captures the critical features required to elevate GeoVision AI from a strong regional AI prospectivity and mapping tool into a world-class, professional-grade platform used daily by geologists, geoscientists, metallurgists, exploration managers, and investors.

It builds on the existing `DEVELOPMENT_LOOP.md` and incorporates the high-impact gaps identified through competitive analysis (Leapfrog Geo, Surpac, Micromine, CoreElement.AI, Mineral Forecast, SensOre, KoBold-style systems, etc.) as of August 2026.

---

## 1. Core Philosophy for World-Class Status

A world-class mineral exploration platform must:

- Deliver **defensible, audit-ready** outputs that survive board, investor, and regulatory scrutiny (JORC / SAMREC / NI 43-101 aligned).
- Support the full workflow from **regional reconnaissance → district targeting → deposit-scale 3D modelling → drill planning → field execution → model update**.
- Embed **geological knowledge** (mineral systems) rather than pure black-box ML.
- Provide seamless **interoperability** with industry standards (especially Leapfrog Geo).
- Quantify **uncertainty** rigorously.
- Serve both **office** and **field** users with continuous data flow.
- Include early **economic and metallurgical** considerations.

---

## 2. Priority Feature Categories

### 2.1 True 3D Geological Modelling & Dynamic Visualization
**Status**: Currently under-emphasised (primarily 2D map + heatmap).

**Critical capabilities**:
- Implicit modelling (RBF / radial basis functions) of lithology, structures, veins, and grade shells.
- Structural trends, fault networks, and chronology rules (especially Lufilian Arc / Copperbelt fold-and-thrust systems).
- Interactive cross-sections, 3D block models, and fully linked 2D/3D views.
- Dynamic model updates when new drilling or data arrives.
- Face/outcrop mapping and polyline tools that feed the model.
- High-quality 3D scene export and sharing.

**Why critical**: Professional users live in 3D. Without this, GeoVision remains a targeting layer rather than a full interpretation environment. Leapfrog Geo sets the industry standard here.

**Phasing**: Phase 3–5 (start with cross-sections and simple implicit surfaces, then full modelling).

---

### 2.2 Rigorous Uncertainty Quantification & Probabilistic Outputs
**Status**: Lightly addressed.

**Critical capabilities**:
- Confidence intervals / probability distributions per cell or target.
- Monte Carlo or ensemble simulations that propagate input uncertainty (detection limits, geophysical resolution, structural interpretation alternatives).
- Risk maps combining geological uncertainty with economic and logistical factors.
- Clear model drivers linked to mineral-system knowledge (beyond generic SHAP).
- Ensemble model outputs and sensitivity analysis.

**Why critical**: A single prospectivity score is insufficient for high-stakes decisions. Boards and competent persons demand quantified uncertainty.

**Phasing**: Phase 2–4 (build into AI core early).

---

### 2.3 Drill-Target Optimisation & Campaign Planning
**Status**: Missing.

**Critical capabilities**:
- Multi-objective optimisation (geological value × access cost × drilling cost × expected information gain).
- Specific recommended drillhole locations, orientations, depths, and spacing.
- Grid / pattern planning tools with live 3D interaction.
- What-if scenarios (“budget for only 3,000 m — which holes?”).
- Active learning loop: completed holes automatically update the model.
- Export of planned collars ready for Leapfrog / drilling contractors.

**Why critical**: Moving from “high prospectivity polygon” to “here are the 12 highest-value holes” is a major differentiator and directly reduces exploration cost.

**Phasing**: Phase 3–5.

---

### 2.4 Full Audit Trail, Versioning & Compliance-Ready Reporting
**Status**: Partially covered via provenance, needs strengthening.

**Critical capabilities**:
- Automatic logging of every analysis, model run, parameter change, and data version.
- One-click export of complete methodology + data provenance + weather snapshot + uncertainty for internal memos or formal reports.
- Collaborative annotation, comments, and shared project snapshots.
- Support for JORC, SAMREC, NI 43-101 style sections.
- Immutable version history of models and interpretations.

**Why critical**: Geologists and metallurgists must defend decisions years later. Auditability is non-negotiable for institutional and regulatory use.

**Phasing**: Phase 1–3 (foundational).

---

### 2.5 Mineral-System-Constrained AI (Not Pure Black-Box ML)
**Status**: Baseline XGBoost/Random Forest planned; needs elevation.

**Critical capabilities**:
- Explicit mineral-system frameworks (source → pathway → trap → preservation) guiding feature engineering and model architecture.
- Graph neural networks or knowledge-graph approaches that respect spatial relationships between lithology, structures, and alteration.
- Ability for senior geologists to inject expert rules or veto relationships.
- Continuous learning from both successes and failures (including negative drill results).
- Domain-knowledge embedding (e.g., redox controls, Co enrichment patterns for Copperbelt).

**Why critical**: Generic ML on feature stacks is table stakes. World-class tools embed geological knowledge for better generalisation and trust.

**Phasing**: Phase 2–4.

---

### 2.6 Early-Stage Economic + Metallurgical Evaluation
**Status**: Almost completely missing (metallurgists currently invisible).

**Critical capabilities**:
- Preliminary grade-tonnage curves and simple NPV scenarios using public or user-supplied cost/price assumptions.
- Mineralogy-aware recovery estimates and process implications (especially important for Co, Cu, Li, and complex Copperbelt ores).
- Linkage between predicted mineralogy (remote sensing + geochem) and likely processing challenges.
- Scenario testing of cut-off grades and recovery assumptions.

**Why critical**: Turns pure exploration targets into “exploration + early project value” targets that metallurgists and project teams can use.

**Phasing**: Phase 4–6.

---

### 2.7 Field-to-Office Continuity (Mobile + Offline)
**Status**: Weather integration planned; field app missing.

**Critical capabilities**:
- Robust offline-capable mobile/tablet app for logging (lithology, structure, samples, photos, GPS tracks).
- Seamless sync back to the central project with full QA/QC.
- Real-time operational risk (access, dust, heat stress, drone windows) extending the existing weather module.
- Photo and core image capture with spatial tagging.

**Why critical**: Exploration happens in the field. Closing the loop between office models and field reality is essential for rapid iteration.

**Phasing**: Phase 4–6.

---

### 2.8 Enterprise-Grade Collaboration, Interoperability & Data Governance
**Status**: Basic auth and upload planned; needs major expansion.

**Critical capabilities**:
- Multi-user projects with role-based permissions and near-real-time collaboration.
- First-class support for industry formats and direct hand-off to Leapfrog Geo, Surpac, Vulcan, Datamine, ArcGIS, OMF, etc.
- Strong data-cleaning, levelling, and validation pipelines (especially multi-survey geochem and geophysics).
- API-first design so larger companies can embed GeoVision outputs.
- Centralised data governance and access control.

**Why critical**: Real exploration teams are multi-disciplinary and multi-software. Siloed tools fail.

**Phasing**: Phase 1–5 (interoperability early, full collaboration later).

---

### 2.9 ESG & Tenure Intelligence Layer
**Status**: Tenure/regulatory mentioned lightly.

**Critical capabilities**:
- Live or frequently updated overlays for protected areas, community land, water resources, biodiversity sensitivity, and carbon implications.
- Simple impact scoring that can be weighted into target ranking.
- Clear tenure status and competing applications (where public data exists).
- ESG risk flags on targets.

**Why critical**: Modern exploration is constrained by ESG and social licence. Ignoring this creates non-viable targets.

**Phasing**: Phase 3–5.

---

### 2.10 Multi-Scale “Data Cube” Experience
**Status**: Regional focus strong; deposit-scale needs work.

**Critical capabilities**:
- Fluid movement from regional (hundreds of km) reconnaissance → district-scale targeting → deposit-scale detailed modelling without losing context.
- Consistent data model and visualisation across scales.
- Hierarchical project structure (region → district → project → model).

**Why critical**: Users need to zoom in and out seamlessly. Fragmented scale experiences frustrate professionals.

**Phasing**: Phase 2–5.

---

## 3. Leapfrog Geo Integration (Key Interoperability Feature)

Leapfrog Geo is the dominant 3D geological modelling platform. Seamless interoperability is essential for world-class status.

### 3.1 Recommended Integration Strategy

| Priority | Method                        | Ease          | Depth     | Recommendation                  |
|----------|-------------------------------|---------------|-----------|---------------------------------|
| 1        | File-based + OMF              | High          | Excellent | Immediate implementation        |
| 2        | Common industry formats       | High          | Good      | Parallel with OMF               |
| 3        | Seequent Evo (cloud APIs)     | Medium–High   | Highest   | Strategic medium-term goal      |

### 3.2 File Formats (Strong Support in Leapfrog)

- **Drillholes / Planned holes**: CSV (collar + survey + intervals), AGS, LAS
- **Meshes / Surfaces**: DXF, GOCAD (.ts), Surpac (.dtm/.str), OBJ, Datamine, Micromine, Leapfrog .msh
- **GIS / Vectors**: Shapefile, MapInfo, ESRI GeoDatabase
- **Grids / Rasters**: GeoTIFF, Arc/Info, Surfer .grd, Geosoft .grd
- **Block models**: CSV, Surpac .mdl, Datamine .dm
- **Points / Polylines / Structural**: CSV, DXF, various mining formats

### 3.3 Open Mining Format (OMF)

- Best single-file multi-object exchange format.
- Officially supported by Leapfrog (v0.9 historically, current support includes v2.0).
- Python libraries available (`omf`, `mira-omf`, `omfvista`, `omfpandas`).
- Ideal for packaging AI surfaces, targets, drill recommendations, and attributes.

### 3.4 Seequent Evo (Longer-Term)

- Modern cloud platform with open APIs and official Python SDK (`evo-python-sdk`).
- Supports structured Geoscience Objects (points, meshes, drillhole sets, geological models, numeric models, grids, etc.).
- Leapfrog can publish to / import from Evo workspaces.
- Enables near real-time sync for users with Evo entitlements.
- Requires app registration on Seequent Developer Portal (OAuth).

### 3.5 Implementation Roadmap for Leapfrog Interoperability

**Phase 1 (Quick Win)**  
- “Export for Leapfrog” button.  
- Generate OMF (surfaces + points + lines) + planned drill collar CSVs + GeoTIFFs + Shapefiles.  
- Package as ZIP with clear CRS, metadata, and provenance.  
- Support common imports (CSV drillholes, meshes, OMF) for visualisation or further AI processing.

**Phase 2**  
- Improve mesh quality and attribute richness.  
- Add simple 3D scene previews of the exported package.  
- Detailed user documentation for import steps.

**Phase 3 (Strategic)**  
- Register GeoVision as an Evo app.  
- Implement Evo Python SDK for bi-directional sync of targets, models, and drilling.  
- Explore formal partnership or certified integration status with Seequent.

---

## 4. Phasing Summary (Aligned with DEVELOPMENT_LOOP.md)

| Phase | Focus                                      | Key World-Class Features Added                          |
|-------|--------------------------------------------|---------------------------------------------------------|
| 0–1   | Foundation + Data Layer                    | Provenance foundations, basic interoperability formats  |
| 2     | AI Core                                    | Uncertainty quantification, mineral-system constraints  |
| 3     | Visualization + 3D start                   | Cross-sections, simple implicit surfaces, drill optim. start, ESG overlays |
| 4     | Polish + Professional                      | Full audit/reporting, economic/metallurgical modules, mobile field start |
| 5     | Productionization                          | Full 3D modelling, collaboration, Evo integration       |
| 6+    | Continuous Improvement                     | Advanced active learning, multi-scale data cube maturity, deep metallurgy |

---

## 5. Success Metrics for World-Class Status

- Geologists can move from AI target → 3D model → planned drillholes → field logging → updated model in a single continuous workflow.
- Outputs are routinely used in formal reporting and board presentations.
- Leapfrog users regard GeoVision as a preferred upstream AI and data preparation tool.
- Metallurgists and project economists engage with early-stage outputs.
- Users quantify and communicate uncertainty confidently.
- Field teams contribute data that measurably improves models within days.

---

## 6. Next Actions

1. Review and prioritise features with domain experts (geologists + metallurgists).
2. Create GitHub epics/issues for the top 5 features.
3. Prototype OMF export and planned-drill CSV generation.
4. Update `DEVELOPMENT_LOOP.md` to reference this document.
5. Begin technical spikes on 3D visualisation stack and uncertainty frameworks.

---

**Document Version**: 1.0  
**Date**: 2026-08-08  
**Related**: `docs/DEVELOPMENT_LOOP.md`  

This roadmap is living. As GeoVision matures, features will be refined based on user feedback and technical feasibility.