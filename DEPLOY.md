# Long-Term Public Deployment

This app needs a host that can run a Python web service because the UI calls local APIs and uses SQLite.

## Render Blueprint Deployment

1. Push this repository to GitHub.
2. In Render, choose **New +** -> **Blueprint**.
3. Connect the GitHub repository.
4. Render will read `render.yaml` and create one free Python web service.
5. After deployment, Render will provide a long-term URL like:
   `https://fl-hub-network-planning.onrender.com`

## Notes

- The current app uses only Python standard library, so there is no `requirements.txt`.
- The SQLite database is initialized on first boot if `webapp/hub_model.db` does not exist.
- The free deployment does not include a persistent disk. Edits made through the web app can be lost after service restarts, rebuilds, or redeploys.
- External map and chart assets still load from public CDNs, so the deployed app needs internet access.
