# Install

1. Create a **public** GitHub repository named exactly `nevishko` under the account `nevishko`.
2. Upload all files from this package, preserving the `.github/workflows/` and `scripts/` folders.
3. In repository **Settings → Actions → General**, set **Workflow permissions** to **Read and write permissions**, then save.
4. Open **Actions → Update galaxy activity → Run workflow**.
5. When it succeeds, the `output` branch will contain `galaxy.svg`; the README will display it.

The workflow uses GitHub's built-in `GITHUB_TOKEN`; no personal access token is needed.
It refreshes daily. The live total and current streak are fetched from GitHub on each run.
The screenshot showed 1,033 contributions, but the generated graphic will use the live data.
