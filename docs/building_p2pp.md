# Building P2PP

First generate the Qt resource module (required before GUI startup or packaging):

    pyrcc5 -o image_rc.py image.qrc

Install the platform requirements file (`requirements-win.txt`, `requirements-linux.txt`,
or `requirements-mac.txt`), then build with the same command CI uses in
`.github/workflows/build-packages.yml`:

    python setup.py build_exe                # Windows cx_Freeze (CI adds VC++ DLLs, portable ZIP, MSI)
    python setup.py bdist_msi --skip-build   # Windows MSI, after build_exe
    python setup.py py2app                   # macOS .app (CI wraps in DMG)
    python setup.py bdist_rpm                # Linux RPM (CI also builds .deb via sdist + dpkg-buildpackage)

Build outputs land inside `build/` and `dist/`. Note the executable path to use inside
PrusaSlicer as a Post Processing script.