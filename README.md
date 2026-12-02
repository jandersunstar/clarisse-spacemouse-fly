# SpaceMouse Fly for Clarisse · v0.6

Windows extension for Clarisse iFX 5.0 SP13 and its built-in Python 3. It reads a 3Dconnexion SpaceMouse through Windows Raw Input and controls a navigation camera. It uses the Clarisse Python API and requires no C++ SDK, separate Python installation or Command Port.

## Install or update

1. Extract the ZIP. Open and close Clarisse once to create your Shelf, then close all Clarisse windows before running the installer.
2. From the extracted folder, run `./Install-Shelf.ps1` in PowerShell. It adds **SpaceMouse Fly** and its icon to the Shelf and updates the original scripts, with backups. It retires the old **SpaceMouse Speed** button.
3. The installer adds the included `clarisse-KMJ.xml` in `%APPDATA%\3Dconnexion\3DxWare\Cfg` when a Clarisse driver profile is absent. An existing profile is preserved. If the installer added one while 3DxWare was running, use **Stop 3DxWare** and **Start 3DxWare** in the Windows Start menu.
4. Open **Clarisse iFX 5.0 SP13** from the Start menu. Look for the teal **SpaceMouse Fly** icon in the first category saved in your Shelf configuration.

For manual setup, put the two Python files and `spacemouse-fly.png` in `%APPDATA%\Isotropix\Clarisse\5.0\SpaceMouseFly` and assign `shelf_toggle.py` to a **SpaceMouse Fly** button. Choose `spacemouse-fly.png` as its icon. The bundled 3DxWare profile disables the pitch-to-wheel mapping for Clarisse. If you already use a custom Clarisse profile and pitch still zooms Image View, back up your profile before editing its `HIDMultiAxis_Rx` mapping.

## Navigate and adjust speed

1. In a reopened or recovered scene, select your **SpaceMouse_Fly** camera and click **SpaceMouse Fly**. Fly starts at the camera's saved position and rotation. In a new scene the button creates a navigation camera. If the scene has multiple SpaceMouse cameras, select the one you want.
2. Move the pointer over **3D View** and press **L** to look through the selected camera. Click **SpaceMouse Fly** a second time to turn off the input. Opening another project stops Fly.
3. Under **SpaceMouse Fly** in the camera's **Attribute Editor**, adjust **Spacemouse Move Speed** or **Spacemouse Turn Speed**. The sliders cover **0.10× to 4×**. Type a larger value directly into either field when you need more speed. Changes take effect as you edit them. Existing cameras get the extended range the next time Fly starts. Save the project to save the speeds with that camera. **1×** is the original speed. When the controls are first added, they inherit any saved v0.3 settings on this computer.

## En español

Cierra Clarisse y ejecuta `./Install-Shelf.ps1` desde el ZIP descomprimido. El instalador actualiza **SpaceMouse Fly**, retira el botón **SpaceMouse Speed** y agrega el perfil de 3DxWare si falta. Abre **Clarisse iFX 5.0 SP13** desde el menú Inicio.

Al reabrir una escena, selecciona **SpaceMouse_Fly** y pulsa **SpaceMouse Fly**. La navegación comienza desde la posición y orientación guardadas. Con el puntero sobre **3D View**, pulsa **L** para mirar desde esa cámara. Para detener el modo Fly, pulsa el botón otra vez.

Ajusta **Spacemouse Move Speed** y **Spacemouse Turn Speed** dentro de **Attribute Editor → SpaceMouse Fly**. El deslizador va de **0.10× a 4×**. Para una velocidad mayor, escribe el valor en el campo. **1×** es la velocidad original. Guarda la escena para conservar sus valores.

## Install with an assistant

Give the assistant this ZIP and point it to [INSTALL-LLM.md](INSTALL-LLM.md) for the Windows installation and verification steps.

## Verification

Camera recovery was verified in Clarisse iFX 5.0 SP13 with an isolated saved and reopened project. It reused the saved navigation camera, preserved its pose, retained both speed attributes across reload, stopped Fly during project load and applied camera motion using the saved speeds. The v0.5 update was checked at **8×** in Clarisse iFX and with fresh, repeat and v0.4 upgrade installations. The installer preserved the existing 3DxWare profile.

