# Install SpaceMouse Fly with an LLM

This is the install handoff for an assistant operating on the user's Windows computer. It assumes the user asked to install or update the extension. The target is **Clarisse iFX 5.0 SP13**, using its built-in **Python 3**. The extension and its installer are local.

## Install

1. Extract the ZIP to a folder. Keep `Install-Shelf.ps1`, `clarisse_spacemouse_fly.py`, `shelf_toggle.py`, `spacemouse-fly.png` and `clarisse-KMJ.xml` together.
2. Check for `%APPDATA%\Isotropix\Clarisse\5.0\shelf.cfg` and open Clarisse windows. If the user has open work, ask them to save and close Clarisse before running the installer. If the Shelf config is missing, have Clarisse iFX open and close once to initialize it. For a customized Clarisse profile location, pass the actual directory with `-Profile`.
3. In the extracted folder, run the following in PowerShell. This installs for the current Windows user.

```powershell
.\Install-Shelf.ps1
```

4. The installer adds the 3DxWare profile if a Clarisse profile is absent and keeps existing profiles. If it added one while 3DxWare was running, tell the user to reload the driver with **Stop 3DxWare** and **Start 3DxWare** from the Start menu. The installer does not restart 3DxWare.
5. Open **Clarisse iFX 5.0 SP13** from the Start menu. In the first saved Shelf category, find **SpaceMouse Fly** with the teal SpaceMouse icon. The installer retains a custom icon already assigned to that button.

## Verify and report

- Check that the Shelf has a single **SpaceMouse Fly** entry pointing to the installed `shelf_toggle.py` and that its icon path points to an existing file. The default installed files are in `%APPDATA%\Isotropix\Clarisse\5.0\SpaceMouseFly`.
- In an empty scene, click **SpaceMouse Fly**. Hover over **3D View** and press **L** to look through the camera. A physical SpaceMouse is needed to verify device movement. Confirm the **SpaceMouse Fly** section in the Attribute Editor contains separate move and turn speeds.
- In an existing scene with a navigation camera, select **SpaceMouse_Fly** before clicking the Shelf button. Keep tests in a disposable scene if you do not have permission to modify the user's project.
- Report the installed path, what you verified, and the Shelf backup path if the installer printed one. If the installer detects a conflicting script or existing configuration, leave it in place and use the manual setup in `README.md` with the user.

The scripts do not require administrator access, the Clarisse C++ SDK, a separate Python install, the Clarisse Command Port or network access.

