# If the Actions tab is empty

Your computer probably hid the `.github` folder when you uploaded, so GitHub can't see the workflows. These are backup copies of the two workflow files. Add them by hand; it takes about 2 minutes.

1. In your repo, click **Add file → Create new file**.
2. In the name box, type exactly `.github/workflows/build-cv.yml`. The folders are created as you type each `/`.
3. Open `build-cv.yml` in this folder, click the **copy** icon (top right of the file), and paste it into the new file. Click **Commit changes**.
4. Do the same again, this time naming the file `.github/workflows/tailor.yml` and pasting in `tailor.yml` from this folder.
5. Open the **Actions** tab. If it asks, click **I understand my workflows, go ahead and enable them**.

You can delete this folder once both workflows appear in the Actions tab.
