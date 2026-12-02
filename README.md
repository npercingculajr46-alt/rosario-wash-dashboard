# Rosario WASH Observatory
Capstone 1 prototype | Domain 5: Health and Community Welfare.

## Deploy to Streamlit Community Cloud
1. Extract the ZIP. Create a GitHub repository named `rosario-wash-dashboard`.
2. Upload the contents of this folder, preserving `data/` and `.streamlit/` (the latter is optional styling). Commit to `main`.
3. Open https://share.streamlit.io/ and sign in/connect GitHub.
4. Create app from an existing repository. Select your repository, branch `main`, main file `app.py`, and Deploy.
5. Choose Python 3.12 if available. The platform installs requirements.txt automatically.

## Run locally
`python -m pip install -r requirements.txt`

`python -m streamlit run app.py`

## Data integrity
The 2024 baseline is the PSA PSGC population table (11 barangays). The 2020 municipal source extract is separate, never used as barangay-level potability evidence. Blank values mean unavailable, not zero. No fabricated case counts, coordinates, or risk classifications. The source extract should be checked against the original table before final submission.

Upload one authorized aggregated row per barangay per calendar year. Preserve PSGC codes and names. Enter same-year population, household counts, actual safe-water counts (document definition), disease cases by distinct surveillance category, samples tested/passing and official centroid coordinates. Keep blank for unavailable; zero only for confirmed zero. Do not upload personal information. Public deployment requires agency permission and disclosure review of small counts. Uploaded data are not automatically validated for provenance and are not persisted to GitHub by the app.

## Methods
Spearman/Pearson (complete pairs, exploratory minimum 5), global Moran's I (inverse-distance weights, 999 permutations), spatial K-means (standardized water access, selected disease rate, latitude/longitude; silhouette score). Small samples and spatial dependence constrain interpretation. Analyze one year at a time. Screening thresholds are adjustable illustrative planning parameters, not official standards. No causal inference. Evaluation plan: data verification with LGU, sensitivity to clustering parameters/weights, stakeholder usability testing; not yet performed.

## Sources
- https://psa.gov.ph/classification/psgc/barangays/1600307000
- https://rssocaraga.psa.gov.ph/system/files/publication/RSSO-Pub-WPR2026938.pdf#page=130
- https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy
