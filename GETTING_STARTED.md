# Getting started

From nothing to a first image. Windows 10 or 11. No terminal needed.

## 1. What you need

- **Python 3** from python.org. In the installer, tick "Add python.exe to PATH".
- **OpenSSH Client**. Normally already part of Windows. If it is missing, SMACLE's screen says so in red and
  tells you where to add it (Settings > System > Optional features > "OpenSSH Client").
- A **Vast.ai account** with some credit.

## 2. Start SMACLE

Double-click `smacle.bat`. A black window opens (leave it open: it is SMACLE) and your browser shows SMACLE's
screen at `http://127.0.0.1:8190`. Only your own PC can reach that page.

1. Read the disclaimer and press **I understand and accept**.
2. Create an API key on the Vast.ai website, paste it in the field "Paste your Vast.ai API key" and press
   **Save key**. It is stored in `%USERPROFILE%\.smacle\` on your PC only.
3. On the line "SMACLE's SSH key (for the private tunnel)" press **Create and register**. SMACLE makes its own
   key pair and adds the public half to your Vast.ai account. Do this *before* you rent: Vast.ai only gives
   account keys to instances created afterwards.

## 3. Rent an instance (by hand, on the Vast.ai website)

SMACLE never rents for you.

- **Route A, Vast.ai's own template (no image to build):** choose the template named "ComfyUI" (image
  `vastai/comfy`), a GPU, and a disk of 40 GB or more. Leave the template as it is. *This route is not yet tried
  end to end on a real instance; see README.md for what does not work there yet.*
- **Route B, a Stability Matrix image with an SSH server:** everything in SMACLE works, but you need such an
  image; `docs/DEVELOPER_BRIEF.md` describes it.

The first start of an instance takes several minutes (it installs and downloads). SMACLE's screen lists your
instances with their cost per hour; **Start** and **Stop** are there too.

## 4. Open the tunnel and generate

1. Next to your running instance press **Open tunnel to ComfyUI**. SMACLE looks at the instance once, starts
   ComfyUI if needed and waits until it answers. On a fresh Vast.ai-template instance the screen says it is still
   setting itself up, and keeps checking.
2. Press **Open SMACLE Generate**. Choose a model, type a prompt, press **Generate**. A live preview appears.
3. Your images come straight to your PC (folder `Pictures\SMACLE`; change it under **Where your images go** in
   SMACLE Generate). Nothing is left on the instance. If sending straight here ever fails, choose **Via the instance**
   there: the image is then saved on the instance first, copied here and removed there.

Models: paste a Civitai or Hugging Face link in the model list on the main screen and press **Download selected to
instance**. SMACLE puts each file in the right folder for the kind of instance (on route A ComfyUI's own `models`
folders, on route B Stability Matrix's shared folders).

## 5. When you are done

Press **Stop** next to the instance, or **Delete instance** if you do not need it any more. A stopped instance
still costs storage; a deleted one costs nothing and is gone, with everything on it.

## Optional: Stability Matrix's Inference on the instance

An experiment that needs no change to Stability Matrix. It makes Stability Matrix believe it launches a local
ComfyUI, while in fact a tunnel to the instance opens.

1. Put (portable) Stability Matrix in a sub-folder of this folder, for example `SM\`, and install the ComfyUI
   package in it once. It is never really run locally, so the GPU of your PC does not matter.
2. In `SM\Data\Packages\ComfyUI\`: rename `main.py` to `main_comfyui.py`, then copy `smacle_sm_main.py` there
   and rename the copy to `main.py`. (To undo: delete it and rename `main_comfyui.py` back.)
3. Start SMACLE once first (step 2 above), so the API key and SSH key exist, and have an instance running.
   SMACLE's own tunnel does not need to be open.
4. In Stability Matrix press Launch on the ComfyUI package. The console shows what happens; when it prints
   "To see the GUI go to: ...", Inference connects and works as usual.

What it does besides the tunnel is explained at the top of `smacle_sm.py` and in `docs/DEVELOPER_BRIEF.md`.
It puts empty stand-in files in Stability Matrix's own model folders (and removes only those again), so use a
Stability Matrix installation you keep for this.

## If something goes wrong

- The black window and `terminal.txt` (next to the program) say what SMACLE did. Prompts are never written there.
- "ComfyUI was not found on this instance": on a fresh instance, wait a minute, close and reopen the tunnel.
- The tunnel does not open on an instance that existed before step 2.3: that instance never received the SSH
  key. Create a new instance (SMACLE does not yet add its key to an existing instance itself; the Vast.ai website
  can, on the instance's SSH key button).
