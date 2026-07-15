# Long-Term Public Deployment

This app needs a host that can run a Python web service because the UI calls local APIs and uses SQLite.

## Render Blueprint Deployment

1. Push this repository to GitHub.
2. In Render, choose **New +** -> **Blueprint**.
3. Connect the GitHub repository.
4. Render will read `render.yaml` and create:
   - one Python web service
   - one 1GB persistent disk mounted at `/var/data`
   - environment variable `FL_HUB_DB_PATH=/var/data/hub_model.db`
5. After deployment, Render will provide a long-term URL like:
   `https://fl-hub-network-planning.onrender.com`

## Notes

- The current app uses only Python standard library, so there is no `requirements.txt`.
- The SQLite database is initialized on first boot if `/var/data/hub_model.db` does not exist.
- Edits made through the web app persist on the Render disk.
- External map and chart assets still load from public CDNs, so the deployed app needs internet access.
