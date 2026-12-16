# DocViewer
A functional and smart application for write documentations.

<img src="https://github.com/user-attachments/assets/8efd811a-ada7-428b-95b5-22bed9ea7424" width="500">


## How to Use 
- [download](https://github.com/ScherzoLambda/DocViewer_Palace/releases/download/v1.0.0/DocViewer.rar) the desktop version (Windows)
- Linux version comming soon.


## Contibutions
- Clone the repo and start make your improvements

## Build and publish a release

The `Build and publish release` workflow builds Windows x64 and Linux x64 executables with Python 3.13 and PyInstaller. Tests must pass on both platforms before the GitHub Release is published.

Commit and push the application changes, then create and push a version tag:

```bash
git tag v1.2.0
git push origin v1.2.0
```

You can also run the workflow manually from **Actions → Build and publish release → Run workflow**, entering an existing tag. The workflow checks out that tag, generates release notes, and uploads `docviewer-windows-x64.zip` and `docviewer-linux-x64.tar.gz`. Tags containing a hyphen, such as `v1.2.0-beta.1`, are published as prereleases.

The executables include the themes, icons, Markdown extensions, and Qt translations. Publication uses the repository's automatic `GITHUB_TOKEN`; no personal access token is required. The previous release workflows have been replaced to avoid duplicate publications.
