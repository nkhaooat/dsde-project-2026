After reviewing your **DSDE 2110403 Bangkok CCTV Image Analysis** assignment and your current `PLAN.md`, I think there are several interesting alternatives worth considering.

Your existing **“Rain vs Rush”** proposal is already a strong baseline. However, because the grading considers not only completeness but also **interestingness, execution, technical quality, and integration of additional data**, I would explore projects that produce something more distinctive than a conventional traffic dashboard. dsde-project

You have approximately **61,319 images from 100 CCTV cameras**, covering August 25–31, 2026, according to your plan. That's enough for several computer-vision and spatiotemporal-analysis projects, although the one-week duration limits conclusions about long-term behavior. PLAN

# 1. My top 8 project recommendations

I've ranked these based on potential presentation impact, technical depth, feasibility within three weeks, and alignment with the rubric.

| Rank | Project idea | Technical difficulty | Potential impact | Feasibility | My assessment |
|---|---|---|---|---|---|
| 1 | **Bangkok Traffic Digital Twin** | High | ⭐⭐⭐⭐⭐ | High | Best overall |
| 2 | **Rain Resilience & Traffic Vulnerability** | Medium–High | ⭐⭐⭐⭐⭐ | High | Best analytical story |
| 3 | **AI Traffic Anomaly Detection** | High | ⭐⭐⭐⭐⭐ | Medium | Best AI demonstration |
| 4 | **Road Capacity & Utilization Analysis** | Medium–High | ⭐⭐⭐⭐ | High | Best practical application |
| 5 | **CCTV Reliability & Blind Spot Analysis** | Medium | ⭐⭐⭐⭐ | Very high | Most reliable |
| 6 | **Urban Mobility Pattern Discovery** | Medium | ⭐⭐⭐⭐ | Very high | Best data science |
| 7 | **Road Safety & Near-Miss Detection** | Very high | ⭐⭐⭐⭐⭐ | Low–Medium | Ambitious |
| 8 | **Bangkok Traffic Forecasting** | High | ⭐⭐⭐⭐ | Medium | Best predictive ML |

*These ratings are my qualitative assessments, not predicted course grades.*

---

# 2. Detailed project ideas

## 🥇 Option A: Bangkok Traffic Digital Twin

### Title
**Bangkok in Motion: An AI-Powered Traffic Digital Twin Using 100 CCTV Cameras**

### Concept

Build an interactive representation of Bangkok's observed traffic conditions using CCTV images.

Instead of simply displaying congestion statistics, users could explore how vehicle occupancy, traffic composition, and road activity change across space and time.

### Core features

**1. Interactive Bangkok traffic map**

- Display all 100 CCTV locations.
- Color-code camera locations by estimated congestion.
- Provide a time slider.
- Allow users to select a camera and inspect its original image.

**2. Historical replay**

Reconstruct the observed traffic conditions between August 25 and August 31.

For example:

- Tuesday, 08:00 — morning traffic.
- Thursday, 17:00 — evening traffic during rainfall.
- Sunday, 10:00 — weekend traffic.

The dashboard would update all camera indicators simultaneously.

**3. Traffic composition**

Use YOLO to detect:

- Cars
- Motorcycles
- Buses
- Trucks

Analyze how the vehicle mix varies by road type, location, and time.

**4. Additional data integration**

Combine detections with:

- OpenStreetMap road classifications.
- Historical rainfall.
- Bangkok administrative boundaries.
- Public transportation infrastructure.

**5. Traffic intelligence**

Generate comparisons such as:

- Locations with the highest observed vehicle occupancy.
- Roads with unusual traffic patterns.
- Areas most sensitive to rainfall.
- Weekday versus weekend differences.

### Why I like this choice

It provides a complete story covering all four components specified by the assignment:

**Data Engineering → Data Science → BI Dashboard → Insights**

It is also excellent for the required 15-minute presentation because you can demonstrate the entire system visually.

### Important limitation

A true traffic digital twin generally requires much more detailed information and modeling than static CCTV snapshots.

I would describe this project as a **CCTV-based traffic digital-twin prototype** rather than a fully accurate digital twin.

**My rating: 9.5/10**

---

## 🥈 Option B: Rain Resilience & Traffic Vulnerability

### Title
**Rain vs Rush: Identifying Bangkok's Most Rain-Sensitive Traffic Locations**

This is an extension of your original plan.

Rather than just asking whether rain affects traffic, investigate:

> Which locations experience the largest changes in observed traffic conditions during rainfall, and what makes those locations different?

### Proposed workflow

**Step 1: Extract traffic information**

Use YOLO to estimate vehicle counts and occupied road area.

**Step 2: Integrate historical weather**

Retrieve precipitation data for August 25–31, 2026.

**Step 3: Add geographical features**

Use OpenStreetMap to extract road classification, intersections, and nearby infrastructure.

**Step 4: Compare traffic conditions**

Compare rainy and dry observations while controlling for:

- Camera location.
- Hour of day.
- Day of week, where feasible.
- Road category.

**Step 5: Calculate a rain-sensitivity index**

For example:

\[
RSI_i =
\frac{\hat{O}_{i,\text{rain}}-\hat{O}_{i,\text{dry}}}
{\hat{O}_{i,\text{dry}}}
\times100
\]

Where:

- \(RSI_i\) = rain sensitivity at camera \(i\).
- \(\hat O\) = estimated vehicle occupancy under comparable conditions.

Positive values indicate higher observed occupancy during rain.

### Interesting insights

You could investigate whether:

1. Major intersections show larger changes than arterial roads.
2. Rain affects motorcycle visibility or counts differently from cars.
3. Evening traffic responds differently from morning traffic.
4. Rain-related changes differ between central and peripheral Bangkok.

However, **vehicle counts alone cannot reliably measure congestion**. A traffic jam can reduce the number of vehicles entering the camera's view, and rain can reduce detector accuracy.

I would therefore combine vehicle counts with a road-region occupancy measure, show example frames, and validate the detector separately under rainy and dry conditions.

Also, with just one week of observational data, the project can demonstrate associations, not establish that rainfall caused the observed changes.

**My rating: 9.3/10**

---

## 🥉 Option C: AI Traffic Anomaly Detection

### Title
**Bangkok Traffic Sentinel: Detecting Unusual Road Conditions from CCTV Images**

### Concept

Train an anomaly-detection system that identifies unusual changes in observed traffic conditions.

Examples include:

- Unexpected vehicle accumulation.
- Abnormally empty roads.
- Unusual vehicle composition.
- Large changes between consecutive images.
- Possible road obstruction.

### Technical approach

First, generate structured features from every frame:

\[
X_t =
[
N_{\text{car}},
N_{\text{motorcycle}},
N_{\text{bus}},
N_{\text{truck}},
O_{\text{road}},
t
]
\]

Then compare observations against historical patterns for the same camera and time of day.

Possible algorithms:

| Algorithm | Application |
|---|---|
| Isolation Forest | Unusual combinations of traffic features |
| Local Outlier Factor | Detect traffic observations different from similar conditions |
| DBSCAN | Identify unusual traffic states |
| Autoencoder | Learn normal traffic patterns and identify deviations |
| Statistical baseline | Detect changes relative to expected occupancy |

For the three-week schedule, I'd start with a robust statistical baseline and Isolation Forest.

### Dashboard demonstration

Imagine selecting a camera and seeing:

**Traffic anomaly detected**

- Location: Intersection A
- Time: 17:40
- Anomaly score: 0.89
- Observation: vehicle occupancy substantially above the typical value
- Supporting evidence: CCTV image

The anomaly score would be a model-generated value, not a verified accident probability.

### Main problem

There are no confirmed accident or incident labels in the provided dataset.

Consequently, you should not claim to detect accidents reliably without independent validation.

Instead, frame this as detecting **unusual traffic conditions**, followed by manual verification of flagged frames.

**My rating: 8.8/10**

---

## Option D: Road Capacity & Utilization Analysis

### Title
**Are Bangkok's Roads Being Used Efficiently? AI-Based Road Occupancy Analysis**

### Concept

Investigate how much of the visible road surface is occupied by vehicles at different times.

This is particularly interesting because YOLO already produces bounding boxes.

### Approach

For each camera:

1. Define a visible road region.
2. Detect vehicles inside that region.
3. Calculate the fraction of the road region occupied by vehicle detections.
4. Compare occupancy by location and time.

For example:

\[
Occupancy =
\frac{\text{Vehicle-covered road pixels}}
{\text{Visible road-region pixels}}
\]

A segmentation model or carefully clipped bounding boxes can estimate this.

### Potential insights

- Which roads frequently have high occupancy?
- Do roads with more lanes always show higher vehicle counts?
- Which locations have the highest peak-to-off-peak occupancy ratio?
- Does rainfall correlate with increased occupancy?

### Additional interesting extension

Integrate OpenStreetMap lane counts and road classifications.

Compare observed occupancy across road categories.

### Limitation

Image occupancy is not the same as actual road capacity utilization.

The measurements are affected by perspective, camera placement, and occlusion. Occupancy should primarily be compared within the same camera unless a defensible cross-camera normalization method is used.

**My rating: 8.7/10**

---

## Option E: CCTV Reliability & Blind Spot Analysis

### Title
**Can We Trust Bangkok's Traffic Cameras? An Automated CCTV Data Quality Assessment**

This is a completely different direction.

Instead of analyzing traffic, analyze the **quality of the CCTV monitoring system itself**.

### What to investigate

**Image quality**

- Blur.
- Glare.
- Overexposure.
- Underexposure.
- Rain-related visibility degradation.

**Camera reliability**

- Missing observations.
- Duplicate frames.
- Frozen camera feeds.
- Abnormal camera orientation changes.

**Computer vision reliability**

- How often do detections fail in heavy rain?
- Which camera angles produce the lowest detection confidence?
- How does low lighting affect detection accuracy?

### Data science methods

- Image quality metrics.
- Computer vision.
- Clustering.
- Statistical analysis.
- Predictive modeling of detection failure.

### Dashboard

Create a **CCTV Quality Monitoring Dashboard**.

Each camera gets a quality score, with explanations and example images.

### Why this could score well

Your assignment explicitly highlights challenges involving camera angles, low light, glare, shadows, and wet-road reflections on pages 4–5. dsde-project

This project addresses those challenges directly.

It also allows strong data engineering and validation work without requiring an accurate traffic-congestion model.

**My rating: 8.9/10**

---

## Option F: Urban Mobility Pattern Discovery

### Title
**Discovering Bangkok's Hidden Traffic Patterns Through Unsupervised Learning**

### Concept

Can machine learning identify different types of urban roads using only their traffic activity?

### Approach

Aggregate vehicle detections into hourly features for each camera.

For example:

\[
X_i =
[
V_{06:00},V_{07:00},\ldots,V_{21:00}
]
\]

Then apply clustering.

Potential methods:

- K-means.
- Hierarchical clustering.
- PCA.
- UMAP for visualization.
- Dynamic Time Warping for comparing temporal patterns.

### Expected cluster types

You might discover groups resembling:

**Cluster 1: Commuter corridors**

Higher occupancy around morning and evening peaks.

**Cluster 2: Commercial roads**

Activity distributed more evenly throughout the day.

**Cluster 3: Weekend-oriented roads**

Greater activity on Saturday and Sunday.

**Cluster 4: Consistently low-activity roads**

Relatively low vehicle counts throughout the observed period.

These are hypotheses; the actual cluster structure would be determined by the data.

### Interesting addition

Compare learned clusters against OpenStreetMap road types and nearby BTS/MRT stations.

This tests whether visually observed traffic patterns reflect the surrounding infrastructure.

**My rating: 8.6/10**

---

## Option G: Road Safety & Near-Miss Detection

### Title
**Identifying Potentially Dangerous Bangkok Intersections Using Computer Vision**

### Concept

Estimate indicators of risky road interactions.

For example:

- Vehicles approaching pedestrian crossings.
- High motorcycle concentrations.
- Vehicles entering unusual road regions.
- Pedestrian–vehicle proximity.

### Technical stack

Potential tools:

- YOLO for detection.
- Segmentation for road and pedestrian-crossing regions.
- Object tracking where sufficiently dense frames are available.
- Spatial interaction metrics.

### Major limitation

Your images are approximately 10 minutes apart.

That makes true near-miss detection impractical because such events usually unfold within seconds.

You could still study **static road-safety exposure indicators**, such as pedestrian/vehicle coexistence and motorcycle density.

However, those indicators should not be presented as confirmed near-miss or accident rates.

**My rating: 7.0/10 for this dataset**

With continuous video, this concept would be much more promising.

---

## Option H: Bangkok Traffic Forecasting

### Title
**Predicting Bangkok Road Occupancy Using Historical CCTV and Weather Data**

### Concept

Build a model to predict future traffic conditions using historical CCTV-derived measurements.

### Features

- Camera ID.
- Hour.
- Day of week.
- Historical vehicle counts.
- Occupancy.
- Rainfall.
- Road classification.

### Models

Start with:

- Historical hourly baseline.
- Linear regression.
- Random Forest.
- LightGBM.

Compare prediction error using MAE and RMSE.

### Interesting demonstration

A dashboard allows the user to select a location and view:

- Observed occupancy.
- Predicted occupancy.
- Prediction error.
- Weather conditions.

### Limitation

Seven days of data are insufficient to train a robust next-day forecasting system, especially when only one example of each weekday exists.

A more defensible task would be **short-horizon occupancy prediction**, such as 10–30 minutes ahead, using chronological train/test splits.

**My rating: 8.0/10**

---

# 3. Which projects are best for your assignment?

I would narrow the choices to these four.

| Criteria | Digital Twin | Rain Resilience | Anomaly Detection | CCTV Quality |
|---|---|---|---|---|
| Data Engineering | Excellent | Excellent | Excellent | Excellent |
| Data Science | Strong | Excellent | Strong | Strong |
| Dashboard | Excellent | Excellent | Excellent | Strong |
| Meaningful insights | Strong | Excellent | Moderate–Strong | Excellent |
| Additional data integration | Excellent | Excellent | Strong | Moderate |
| Presentation impact | Excellent | Excellent | Excellent | Strong |
| Validation difficulty | Medium | Medium–High | High | Low–Medium |
| Three-week feasibility | High | High | Medium | Very high |

The assignment requires four distinct components, and it explicitly states that web scraping does not count toward the Data Engineering component. For additional data collection, you need either at least three simple/API sources or one interactive source requiring advanced scraping tools. dsde-project

I would make sure any selected project has genuine pipeline orchestration, data-quality validation, and integration of useful external data rather than adding sources purely to satisfy the requirement.

---

# 4. An alternative I particularly recommend: Combine three concepts

Rather than selecting only one idea, I think the strongest overall result could be:

# **Bangkok Traffic Intelligence**
### *A CCTV-Based Urban Traffic Monitoring and Rain Resilience Platform*

This would combine:

**A. Digital Twin → Main application**

A map-based dashboard showing observed traffic conditions.

**B. Rain Resilience → Main scientific investigation**

Analyze how traffic conditions differ between rainy and dry periods.

**C. Anomaly Detection → AI extension**

Identify unusual observations worth investigating.

### Architecture

```text
               RAW CCTV DATA
               61,319 Images
                    |
                    v
            Data Ingestion
         Validation & Cleaning
                    |
                    v
              YOLO Detection
             Vehicle Extraction
                    |
                    v
             Structured Tables
                    |
         +----------+----------+
         |          |          |
         v          v          v
     Weather      OSM       BMA Data
       API        Data       Sources
         |          |          |
         +----------+----------+
                    |
                    v
             Feature Store
                 DuckDB
                    |
         +----------+----------+
         |          |          |
         v          v          v
      Traffic     Rain       Anomaly
      Analysis   Analysis    Detection
         |          |          |
         +----------+----------+
                    |
                    v
             BI Dashboard
           Streamlit + Plotly
                    |
                    v
             Actionable Insights
```

### Dashboard design

I would create four pages:

| Page | Features |
|---|---|
| **1. Traffic Explorer** | Map of 100 cameras, time slider, vehicle counts, CCTV images |
| **2. Rain Impact** | Rainfall vs occupancy, camera-level comparisons, statistical results |
| **3. Traffic Patterns** | Hourly activity, clustering, weekday/weekend differences |
| **4. Anomaly Explorer** | Unusual traffic observations, anomaly scores, annotated images |

This gives the presentation multiple genuinely interesting features while retaining a single coherent narrative.

The anomaly page could be treated as optional if time becomes tight.

---

# 5. Three improvements I would make to your current PLAN.md

Your current plan is already technically ambitious. I would make three adjustments before implementation.

### Improvement 1: Prioritize occupancy over raw vehicle counts

A camera with 15 vehicles is not necessarily more congested than one with 8 vehicles.

Differences in road geometry, camera field of view, and vehicle movement make direct comparisons unreliable.

I would calculate both:

\[
\text{Vehicle Count}=N
\]

and

\[
\text{Visible Road Occupancy}
=\frac{\text{Estimated vehicle-covered road area}}
{\text{Road ROI area}}
\]

Then compare camera-level changes relative to each camera's baseline.

This is a better starting point than treating raw counts as a universal congestion index.

### Improvement 2: Add a proper computer-vision evaluation

Your plan proposes manually labeling approximately 100 images.

That's useful, but I would choose those images carefully.

For example:

| Condition | Images |
|---|---:|
| Daylight, dry road | 25 |
| Daylight, wet road | 25 |
| Low light | 25 |
| High-density traffic | 25 |
| **Total** | **100** |

Measure precision, recall, and vehicle-count error.

For a rainfall project, detector performance under wet conditions is particularly important.

### Improvement 3: Avoid expanding the ML workload too much

With your available V100 GPUs, model inference is unlikely to be the largest obstacle.

The more difficult tasks are likely to be:

- Reliable image annotations.
- Camera-specific road-region identification.
- Correct spatiotemporal analysis.
- Validation.
- Dashboard design.
- Producing a convincing 15-minute presentation.

I would avoid fine-tuning multiple computer-vision models unless your baseline performs poorly.

---

# 6. My final recommendation

Given the **December 6, 2026 deadline**, my ranking would be:

**Best balanced project: Bangkok Traffic Intelligence**

Combine the Digital Twin and Rain Resilience approaches. These naturally complement each other and produce both a compelling dashboard and defensible analytical results.

**Best project if you want to maximize technical AI content: Traffic Anomaly Detection**

Potentially impressive, but the lack of labeled incidents makes rigorous evaluation difficult.

**Best project if you want reliable results with lower implementation risk: CCTV Quality Analysis**

This offers strong data engineering, practical insights, and straightforward quantitative validation.

**Most academically interesting project: Rain Resilience**

This offers more opportunities for hypothesis testing, regression, uncertainty estimation, and careful interpretation than simply creating a traffic map.

### One additional consideration

Since the project is worth **15% of the course grade**, with **10% for implementation and 5% for the submission package**, I would prioritize a well-validated, polished system over attempting too many sophisticated models. dsde-project

**If I were choosing for your group, I would select “Bangkok Traffic Intelligence” with Rain Resilience as the central research question and the Digital Twin as the presentation interface.** It offers the strongest combination of interesting analysis, practical utility, technical depth, and visual presentation without requiring an unrealistic amount of work in three weeks.
