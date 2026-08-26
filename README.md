# Sunderland UAV Photogrammetry – End-to-End UAV/GIS Workflow

End-to-end UAV photogrammetry and GIS case study based on imagery captured over Fairleigh Road, Sunderland, UK using a DJI Mini 4K.

The project demonstrates a complete workflow from **input image QA and photogrammetric processing through terrain-model validation, relative-height analysis, point-cloud inspection and final cartographic presentation**.

Two processing strategies were compared:

- **RUN_01 – 2D Mapping:** 31 nadir images, focused on orthophoto and elevation products.
- **RUN_02 – 3D Reconstruction:** 51 images (31 nadir + 20 oblique), focused on improved façade and 3D reconstruction completeness.

The workflow was completed using **WebODM, QGIS, Python / PyQGIS and CloudCompare**.

> **Note:** The survey did not use RTK positioning or surveyed Ground Control Points (GCPs). The outputs are presented as portfolio-grade analytical products and should not be interpreted as survey-certified deliverables.

---

## 3D Reconstruction Comparison

![RUN_01 vs RUN_02 3D reconstruction comparison](README_Assets/03_run01_vs_run02.png)

The addition of oblique imagery substantially improved façade reconstruction and overall 3D model completeness compared with the nadir-only dataset.

---

## Project Highlights

| Item | Result |
|---|---|
| UAV platform | DJI Mini 4K |
| Capture date | 01 May 2026 |
| Total imagery | 51 photographs |
| RUN_01 | 31 nadir images |
| RUN_02 | 31 nadir + 20 oblique images |
| RUN_01 dense cloud | ~3.39 million points |
| RUN_02 dense cloud | ~6.56 million points |
| RUN_01 average GSD | 0.91 cm/pixel |
| RUN_02 average GSD | 0.82 cm/pixel |
| Final terrain resolution | 0.25 m |
| CRS | EPSG:32630 – WGS 84 / UTM zone 30N |

### Main Outcomes

- georeferenced orthophoto;
- DSM and refined DTM workflow;
- 0.25 m normalized DSM (nDSM);
- relative-height validation;
- dense LAZ point cloud;
- textured 3D model and GLB export;
- independent 3D QA in CloudCompare;
- comparison of nadir-only vs nadir + oblique reconstruction;
- three final QGIS presentation layouts;
- complete technical report.

---

## Workflow

The project followed a structured workflow designed to validate both the source imagery and the derived photogrammetric products.

### 1. Input Image QA

Before processing, the UAV imagery was reviewed using a combination of:

- EXIF metadata inspection with ExifTool;
- Python-based automated image-quality screening;
- manual KEEP / REJECT review;
- spatial image-distribution QA in QGIS.

The final selected dataset was classified as:

**READY FOR PHOTOGRAMMETRY**

### 2. Photogrammetric Processing

Two WebODM processing runs were used for different objectives:

**RUN_01 – 2D Mapping**
- 31 nadir images;
- orthophoto and elevation-product generation;
- ~3.39 million dense points;
- 0.91 cm average GSD.

**RUN_02 – 3D Reconstruction**
- 51 images: 31 nadir + 20 oblique;
- high-quality point cloud and 3D mesh;
- ~6.56 million dense points;
- 0.82 cm average GSD.

The comparison demonstrated that nadir imagery performed well for top-down mapping, while oblique imagery substantially improved reconstruction of vertical building surfaces.

### 3. Terrain Model QA and Refinement

The automatically generated WebODM DTM was visually inspected before being accepted for further analysis.

![Automatic WebODM DTM QA](README_Assets/04_dtm_qa_issue.png)

The automatic DTM contained interpolation artefacts and retained structure in areas with limited direct ground observations.

Instead of using it directly, the workflow was refined by:

1. inspecting point-cloud classification;
2. extracting ground-class points;
3. testing alternative rasterisation and gap-filling methods;
4. rejecting Fill NoData results that introduced visible interpolation artefacts;
5. generating a refined terrain surface using TIN interpolation;
6. aligning the DSM to the final 0.25 m terrain grid.

The final normalized DSM was calculated as:

**nDSM = aligned DSM − refined DTM**

---

## Relative Height Analysis

![Relative Height Model](README_Assets/02_ndsm_map.png)

The resulting 0.25 m nDSM represents approximate object height above the estimated local terrain surface.

Representative validation samples produced:

| Feature | Approximate relative height |
|---|---:|
| Road surface | 0.004 m |
| Parked vehicle | 1.33 m |
| Roof slope | 5.36 m |
| Roof ridge | 8.32 m |

These values were used as an internal plausibility check rather than as survey-certified measurements.

---

## 3D Point Cloud QA

The RUN_02 dense point cloud was exported from WebODM in LAZ format and independently inspected in CloudCompare.

![RUN_02 point cloud in CloudCompare](README_Assets/05_cloudcompare_pointcloud.png)

The QA workflow included:

- inspection of overall reconstruction completeness;
- verification of RGB information;
- assessment of roof and façade geometry;
- approximately 1 m thick building and roof cross-sections;
- review of local gaps and edge noise;
- preservation of the CloudCompare Global Shift.

The RUN_02 point cloud contained approximately **6.56 million points**.

The central survey area showed coherent roof and building geometry, while local reconstruction artefacts remained near survey boundaries, vegetation and areas with weaker image coverage.

Absolute positional accuracy was **not independently verified** because the survey did not include RTK positioning, surveyed GCPs or independent checkpoints.

---

## Final Cartographic Products

### UAV Orthophoto Survey

![Final orthophoto map](README_Assets/01_orthophoto_overview.png)

The final orthophoto layout presents the primary RUN_01 2D mapping product in EPSG:32630.

### Relative Height Model

The final 0.25 m nDSM provides a GIS-ready representation of approximate object height above the refined local terrain surface.

### 3D Reconstruction Comparison

The RUN_01 vs RUN_02 comparison demonstrates the effect of capture geometry on three-dimensional reconstruction.

The principal finding was:

> **Capture geometry had a greater impact on façade reconstruction quality than simply increasing processing settings or point-cloud density.**

Nadir imagery provided strong coverage of roofs and horizontal surfaces, while the addition of oblique imagery significantly improved façade completeness.

---

## Deliverables

The final project package contains:

| Category | Deliverables |
|---|---|
| Technical report | 37-page UAV photogrammetry technical report |
| Maps | Orthophoto, nDSM and 3D reconstruction comparison layouts |
| Raster data | Orthophoto, aligned DSM, refined DTM and nDSM |
| Point cloud | RUN_02 dense LAZ point cloud |
| 3D products | GLB model and textured model export |
| QA documentation | Image QA, terrain QA and CloudCompare inspection evidence |

---

## Tools and Technologies

**Photogrammetry:** WebODM / OpenDroneMap  
**GIS:** QGIS, PyQGIS  
**Point-cloud processing:** CloudCompare, PDAL  
**Automation / QA:** Python, ExifTool  
**Data formats:** GeoTIFF, LAZ, OBJ, GLB, PDF, PNG  
**Coordinate system:** EPSG:32630 – WGS 84 / UTM zone 30N

---

## Limitations

This project was created as a technical UAV/GIS portfolio case study.

The survey was manually flown using a DJI Mini 4K and did not include RTK positioning, surveyed Ground Control Points or independent accuracy checkpoints.

As a result:

- absolute horizontal and vertical accuracy was not independently verified;
- terrain beneath buildings and other occluded surfaces was interpolated;
- nDSM values should be interpreted as approximate relative heights;
- the 3D model contains local edge noise and reconstruction artefacts;
- the outputs should not be treated as certified survey deliverables.

---

## Technical Report

A complete technical report documents the full workflow, processing parameters, QA procedures, terrain-model refinement, 3D assessment, limitations and final conclusions.

**Report:**  
[`Sunderland_UAV_Photogrammetry_Technical_Report.pdf`](09_Deliverables/01_Report/Sunderland_UAV_Photogrammetry_Technical_Report.pdf)

---

## Key Takeaway

This project demonstrates that a successful UAV photogrammetry workflow is not limited to generating outputs.

It requires:

**source-data QA → appropriate capture geometry → photogrammetric processing → independent output validation → GIS analysis → documented limitations → clear final presentation**

The Sunderland case study demonstrates this complete workflow using real UAV imagery and documents both successful outputs and limitations encountered during processing.

