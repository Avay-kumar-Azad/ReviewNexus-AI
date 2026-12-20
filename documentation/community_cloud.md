# Streamlit Community Cloud readiness

**Local candidate only.** The GitHub release is unchanged. Do not deploy the current remote revision expecting these changes. It still has the broader research dependency file. Review the local changes and authorize their commit and push separately before authorizing any deployment.

## Proposed settings

| Setting | Value |
|---|---|
| Repository | Avay-kumar-Azad/ReviewNexus-AI, private |
| Branch and entry point | `main`, `app.py` |
| Python | 3.13 |
| Preferred App URL field | `reviewnexus-ai-avay` |
| Secrets | Leave blank |
| Initial visibility | Private for verification |
| Recruiter visibility | Make only the Streamlit app public after approval |

A public HTTPS check followed Streamlit redirects to HTTP 404. No reservation was made and availability is unconfirmed until the [App URL validator](https://docs.streamlit.io/deploy/streamlit-community-cloud/manage-your-app/app-settings) accepts it. Do not advertise an app link yet.

## Local checks

The Windows test used a fresh Python 3.13.7 environment outside the repository. The two direct requirements were Streamlit 1.68.0 and pandas 3.1.2. The clean installation used the demo list, byte-for-byte identical to the proposed root requirements. Pip reported no broken dependencies. The environment contained 35 distributions including pip. No scikit-learn, Google GenAI, PostgreSQL driver, SQLAlchemy, joblib, Jupyter, Plotly or pytest was installed in the app environment. Test tooling was separate.

The temporary runtime copy contained only app.py, demo_dashboard.py, synthetic_demo.py, requirements.txt and .streamlit/config.toml. All required paths are relative with matching case. The app generates 1,062 fictional observations on demand and runs bound queries against in-memory SQLite. No keys, credentials, remote assets, private data, account workflows, model weights, academic documents or BI reports are required.

- 19 targeted tests passed in 3.06 seconds across tests/test_publication.py and tests/test_release_boundaries.py. The full research suite was not rerun.
- Headless Edge checked the four KPI values, three charts, both filters, mobile reset and the research explanation. The filtered North Arcade and Lighting selection returned 177 records and reset restored 1,062. No document overflow was measured at 1366 ? 820 or 390 ? 844. These were viewport simulations.
- Only 127.0.0.1 listened during validation. No page errors, Streamlit exceptions or external browser requests were observed. The browser and server were stopped.
- A single 38.29-second local run reached HTTP health in 7.73 seconds, the first visible KPI in 27.39 seconds and three chart containers in 30.54 seconds. The server process tree peaked at 125.3 MiB summed working set, used 13.19 CPU seconds and peaked at about 0.88 CPU core over sampled intervals. These samples exclude the browser, can double-count shared pages and cannot predict hosted cold starts or concurrent usage.
- A Windows pip dry run targeting CPython 3.13 Linux x86-64 wheels resolved 34 packages, including 10 Linux-specific wheels. Windows marker evaluation is a limitation. No installed WSL distribution, Docker or Podman was available. A real Linux install and startup remain unverified.

## Hosting and permissions

[Community Cloud](https://docs.streamlit.io/deploy/streamlit-community-cloud) offers free hosting. [Sharing rules](https://docs.streamlit.io/deploy/streamlit-community-cloud/share-your-app) allow one private app at a time. Check the existing workspace before deploying from a private repository. Public app sharing is separate from repository visibility. Do not make GitHub public.

The [runtime guide](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy) supports security-maintained released Python versions. Select 3.13 explicitly. [Dependency discovery](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/app-dependencies) uses the first recognized manifest. Keep the root requirements file minimal. The standalone demo requires neither packages.txt nor system database libraries. Research-only dependencies are in requirements-research.txt.

[Resource figures](https://docs.streamlit.io/deploy/streamlit-community-cloud/manage-your-app) are approximate, dated February 2024 and subject to change. The published ranges are 0.078?2 CPU cores and 690 MB?2.7 GB memory, with storage up to 50 GB. These are not guaranteed allocations. Apps sleep after 12 hours without traffic. An authorized viewer can wake the app. A [manual reboot](https://docs.streamlit.io/deploy/streamlit-community-cloud/manage-your-app/reboot-your-app) interrupts sessions and may take several minutes. Filters and memory-only state can reset. Open the app before interviews.

## Steps after approval

1. Verify the updated files on main and the account's private-app slot. Sign in at [Community Cloud](https://share.streamlit.io/) using the existing GitHub identity. Stop if asked to create an account without approval. [GitHub sign-in](https://docs.streamlit.io/deploy/streamlit-community-cloud/get-started/create-your-account) shares the email address separately from repository access.
2. Review [source control permissions](https://docs.streamlit.io/deploy/streamlit-community-cloud/get-started/connect-your-github-account) under the workspace account menu. Use Settings ? Linked accounts ? Source control. Prefer only the approved repository if that option exists. The [documented private-repository flow](https://docs.streamlit.io/deploy/streamlit-community-cloud/status) requires admin access and broad GitHub repo OAuth permissions to manage a read-only SSH deploy key. The [repo scope](https://docs.github.com/en/apps/oauth-apps/building-oauth-apps/scopes-for-oauth-apps) allows more than read access. Stop if that scope is unacceptable. Do not grant unrelated organization access or paste tokens into app secrets.
3. Choose Create app ? Yup, I have an app. Enter the proposed settings above. Check the name in the form and select Python 3.13 in Advanced settings. Leave secrets empty. Stop before Deploy unless deployment is authorized.
4. After deployment authorization, deploy privately and inspect the build for unexpected dependencies. Test the figures, chart rendering, filter reset and mobile layout on the actual service. Verify the synthetic disclosure and absence of research routes, secrets and private paths.
5. If approved for recruiter access, choose Share ? Make this app public. Verify the resulting URL while signed out and independently confirm that the GitHub repository remains private. Treat future changes on the connected branch as live updates.
