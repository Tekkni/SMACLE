# Getting started

From nothing to a first image. Windows 11 (Windows 10 was not tried; Linux: see step 2). No terminal needed.

## 1. What you need

- **SMACLE itself.** On SMACLE's GitHub page, click **Releases** in the right-hand column, open the newest one and
  click **Source code (zip)** under Assets. Unzip it into a folder of your own, for example in Documents. Not in
  Program Files: SMACLE writes its log and a few small files next to itself.
- **Python 3** from python.org. Go to <https://www.python.org/downloads/windows/>. The big button on the front page and the
  first block of that page ("Python install manager", an `.msix` file) are not what this guide was written for. Scroll down
  to the block "Latest Python 3 Release" and click **Windows installer (64-bit)**. On the first screen of the installer,
  tick **Add python.exe to PATH** (at the bottom) before you press Install.
- **OpenSSH Client**. Normally already part of Windows. If it is missing, SMACLE's screen says so in red and
  tells you where to add it (Settings > System > Optional features > "OpenSSH Client").
- A **Vast.ai account** with some credit. If you make one, [this link](https://cloud.vast.ai/?ref_id=668527) gives the author 3% of what you spend there as Vast.ai credit (no bonus for you; entirely optional).

## 2. Start SMACLE

Double-click `smacle.bat` (on Linux: `smacle.sh`, marked as executable first). A black window opens (leave it open: it is SMACLE) and your browser shows SMACLE's
screen at `http://127.0.0.1:8190`. Only your own PC can reach that page.

1. Read the disclaimer and press **I understand and accept**.
2. Create an API key on the Vast.ai website, paste it in the field "Paste your Vast.ai API key" and press
   **Save key**. It is stored in `%USERPROFILE%\.smacle\` on your PC only.
3. On the line "SMACLE's SSH key (for the private tunnel)" press **Create and register**. SMACLE makes its own
   key pair and adds the public half to your Vast.ai account. Do this *before* you rent: Vast.ai only gives
   account keys to instances created afterwards.

## 3. Rent an instance (by hand, on the Vast.ai website)

SMACLE never rents for you.

Choose Vast.ai's own template named **"ComfyUI"** (image `vastai/comfy`), a GPU, and a disk of 40 GB or more. Leave
the template as it is. It is the only kind of instance SMACLE works with; on another image SMACLE says so when you
open the tunnel.

The first start of an instance takes several minutes (it installs and downloads). SMACLE's screen lists your
instances with their cost per hour; **Start** and **Stop** are there too.

## 4. Open the tunnel and generate

1. Next to your running instance press **Open tunnel to ComfyUI**. SMACLE looks at the instance once, starts
   ComfyUI if needed and waits until it answers. On a fresh Vast.ai-template instance the screen says it is still
   setting itself up, and keeps checking.
2. Press **Open SMACLE Generate**. Choose a model, type a prompt, press **Generate**. A live preview appears.
3. Your images come straight to your PC (folder `Pictures\SMACLE`; change it under **Where your images go** in
   SMACLE Generate). SMACLE aims to leave nothing on the instance (in the author's tests ComfyUI's output folder stayed
   empty, but a mistake or a leftover temporary file is possible). If sending straight here ever fails, choose **Via the instance**
   there: the image is then saved on the instance first, copied here and removed there.
   For finer detail, set **Hires fix** (under Size) to 1 or 2 passes: the image is enlarged and painted again at the
   bigger size. Every pass takes extra GPU time; the card shows the size it gives.
   Different models like different prompts (quality words in front, or none). If you tick **Fill in the advised quality
   prompts when I switch model type** (under Model, off until you tick it), SMACLE puts the advice from the model's own
   card into the prompt boxes at once and again when you change to another type of model, in front of what you typed, with an empty
   line after it (a box that holds your own text is left alone unless you also tick "Put them before my own text"; the
   message under the boxes says what happened). When you change to a model that advises nothing, SMACLE only takes out the block
   it put there itself; your own text always stays. You can always edit it, and the line under the ticks says where it comes from.
4. Which text encoder suits your model best, or which checkpoint? In the card **Compare checkpoints, text encoders or CFG values** press **Open the
   comparison page**. Under **1. What to compare** choose checkpoints, text encoders, or both crossed, and tick
   two or more (take the one a model was made with along, as a reference). Checkpoints are listed by type; open a type to
   choose its text encoder and VAE, and to see its own sampler, scheduler, steps, CFG and CLIP skip: they are filled in
   beforehand, what stands there is what is sent, and each type can have CFG in steps. **Give every type Generate's
   settings** makes them all alike. Under **2. Prompts** use yours, SMACLE's **test prompts** (each testing one thing
   such as colours or counting) or your own, one per line. Under **3. Settings** choose the size, the seed and the number
   of seeds; LoRAs, upscaler and hires fix are folded under it. These are this page's own: **Copy Generate's settings and
   prompts** at the top takes them over, and nothing changes here by itself. The page
   shows how many images that makes; press **Start**.
   Have a picture whose prompt and settings you want to test? Drop it anywhere on this page.
   It is blind: click the best image in each
   row, then press **Show which is which** to see whose picks won (after **Stop this comparison**, **Show the names
   anyway** does it without all the picks). **⤢** opens an image full size: the arrow keys go
   through the images, **F** picks it, the slider under the image, the mouse wheel or **]** and **[** zoom in (drag to
   move, **0** for the whole image), and a click on the image puts a numbered red ring around what looks off, with
   the cursor ready for a word why ("hands", "hair"; Enter keeps it, and the word is optional). The reasons stand
   under the image. Click a ring to change its word; **Delete** (or **Remove this mark**) takes it away. The marks are
   counted per model. **Save as one image** (one sheet at full size) keeps it blind and leaves your picks off, to
   judge it again later or to show someone; **Save with my picks and marks** draws your judgement on it, with the
   reasons under each image. Each test prompt says whether it was written for a standing or a lying image; when it
   does not fit your size, the page says so and can make it in its own frame (width and height swapped, the same
   time). The page says first how many images it makes and roughly what that costs.
5. To make an image again, or start from someone else's: drop the PNG anywhere on SMACLE Generate, or press
   **Settings from an image** at the top (next to "ComfyUI log"). Its prompt, model, sampler, size, seed and the rest
   are filled in, as far as the image says them and the instance has them; a box under the title says what was
   filled in and what was not. It works with images from SMACLE, ComfyUI, Stability Matrix, A1111, Forge and Civitai
   (PNG only). Nothing of the image leaves your PC.

Models: paste a Civitai or Hugging Face link in the model list on the main screen and press **Download selected to
instance**. SMACLE puts each file in the right one of ComfyUI's own `models` folders.

Under each model's size a small label says where it comes from: Civitai, Hugging Face, or the website of another link.
With **From** above the list you see only the models from one of them; Select all and Deselect all then work on
those.

Want to be sure a download from Civitai arrived undamaged? Tick "After a download from Civitai, check the file against
Civitai's fingerprint" at the top of the Models card. The instance then reads the file once more after each download
(it takes a little longer, which is why it is off by default); a damaged file is removed and the list says so.
A download that pauses for a moment and picks up again, or has to start again in one go, says so in SMACLE's log
(**Open the logs**, under **Advanced**).

A long list? Type a word of a model's name, file name, base model, type or site in **Find in your list** above it; only
the models that contain it stay in view, and Select all and Deselect all then work on those.

Sets: tick the models you always want, type a name next to **Save as set** and press it. The models already on your
instance go into the set as well. With **Show** on "on the instance" their tick boxes are greyed out (nothing to
download there); with **Show** on "all" you can tick them like the others. **Tick this set** ticks those models again in one
click; **Change this set** lets you choose its models yourself, also the ones on the instance, and save it again or
under a new name. One set can be your default set for new instances: choose it in the list and tick
"Default set for new instances"; on a new instance its models are then ticked by themselves. There is only one
default set: ticking it for another set takes it away from the first, and the text next to the tick box says which
set is the default now. You still press **Download selected to instance** yourself. On a new
instance the list shows only the models that are not on it yet.

## 5. When you are done

Press **Stop** next to the instance, or **Delete instance** if you do not need it any more. A stopped instance
still costs storage; a deleted one costs nothing and is gone, with everything on it.

## Optional: chat with a language model (KoboldCpp)

SMACLE can start KoboldCpp on the same running instance, so you can talk to a language model on its GPU, for example to
brainstorm prompts with a character card. KoboldCpp and ComfyUI share the GPU's memory, so a small or medium model is
the safer start. A large model also needs that much free disk space on the instance. What was and was not seen of
this on a real instance is in the table in `README.md`.

1. On SMACLE's main screen, find the card **KoboldCpp: chat with a language model**.
2. Choose the instance and a model: one of the four ready-made ones, or **Your own link to a .gguf file…** with a direct
   `https` link to one `.gguf` file that downloads without signing in. SMACLE remembers your own links on this PC.
3. Optional: a **Story file**, the full path of a KoboldAI Lite save (`.json`, at most 2 MB), then **Use**. It goes to the
   instance only for the start and is removed again when KoboldCpp has read it.
4. Press **Start KoboldCpp**. The first start downloads KoboldCpp (one fixed version, checked by its fingerprint) and
   the model; a large model takes a while. When the card says it is ready, press **Open KoboldAI Lite**. In a wide window
   (at least 1700 pixels) SMACLE Generate shows the chat in a column on the right.
5. When you are done, press **Stop KoboldCpp**. The files stay on the instance for a next start, and a deleted instance takes
   everything with it. To free disk space without deleting the instance, press **Show downloaded models** and then
   **Delete on instance** next to a model; a next Start with that model downloads it again. Remember that an instance you leave running keeps costing money.

What you type in the chat is not written to SMACLE's log.

## Optional: Stability Matrix's Inference on the instance

SMACLE can run in package mode (`python smacle.py --port <port>`, with `smacle_pages.py` and `smacle_kobold.py` in the same folder; the launch contract is in
`docs/DEVELOPER_BRIEF.md`, "Package mode"): it finds the running instance, opens the tunnel, waits for ComfyUI and
prints ComfyUI's ready line, which is what a launcher waits for; Inference then connects to the port like to any
running ComfyUI. A Stability Matrix package that starts it does not exist yet, and package mode has not
been seen working with a real launcher. Until such a package exists, this repository has no ready-made way to use
Inference with SMACLE: the stand-in that did this until SMACLE 0.97.0 (it swapped ComfyUI's `main.py` inside Stability Matrix) is no longer
shipped, and its files are in the git history. If you still have it from an earlier copy, it keeps working with
that copy, but it is not kept up with newer versions of SMACLE.

An image made in SMACLE Generate (with "Save the settings, prompt and workflow inside each image" ticked) can be
dragged from its folder onto Inference's Text to Image tab. By Stability Matrix's source (read in its public
repository, not run), Inference then fills in the prompt, steps, CFG, seed, size, the model and, for the common samplers, the
sampler; LoRAs, text encoder and VAE you choose there yourself. An image made with that tick box off carries no
settings, and Inference says "File does not contain SMProject or Parameters Metadata".

Image-to-video with Wan: Inference asks for a CLIP Vision model. Add `clip_vision_h.safetensors` to SMACLE's
model list (from Comfy-Org's "Wan_2.1_ComfyUI_repackaged" on Hugging Face, folder `split_files/clip_vision`) and
download it to the instance; it gets the type ClipVision by itself. Inference's own download entries in that list
would put it on your PC instead. Use Stability Matrix 2.17.1 or newer: older versions name the uploaded image with a
Windows path that ComfyUI on the instance cannot find ("Invalid image file"), for image-to-video, ControlNet,
IP-Adapter and image-to-image alike. The release notes of 2.17.1 say this is fixed; it has not been tried with SMACLE
(`docs/DEVELOPER_BRIEF.md`, B12).

## If something goes wrong

- The black window and `terminal.txt` (next to the program) say what SMACLE did. Prompts are never written there.
- Once ComfyUI answers after a start or a restart, the log has one line that begins "ComfyUI on instance ... is up:".
  It ends with the SMACLE version and three short codes, for example `(file d6b3500b, pages bde192c5, kobold 1a2b3c4d)`. The codes are
  a fingerprint of the three program files (`smacle.py`, `smacle_pages.py` and `smacle_kobold.py`) that are really running, so a report
  shows which copy was used, also when an old file was left in place by mistake. Nothing is sent anywhere. When you
  report a problem, paste that line.
- Asking a chat model for help? Do not paste a command from it into a terminal unless you can read every character
  of it. SMACLE itself needs no terminal.
- Want to see more? At the bottom of the main screen, under **Advanced**, **Open the logs** shows every log on one
  page, each in its own box: SMACLE on this PC, and ComfyUI, the services and the start of the instance. Tokens
  are hidden there, and so are your prompts.
- "This instance does not run Vast.ai's ComfyUI template": the instance was rented with another template. SMACLE
  works with the template named "ComfyUI" only; rent a new instance with it.
- "The instance is still setting itself up": a fresh instance installs and downloads first (several minutes);
  SMACLE keeps checking and goes on by itself.
- The tunnel does not open on an instance that existed before step 2.3 (for example one made with SMACLE on
  another PC): that instance never received SMACLE's SSH key. Under **Your instances**, open the folded section
  "Using SMACLE on another PC, or after reinstalling?", pick the instance and press **Attach SMACLE's key**. After
  the half-minute countdown, open the tunnel.
- A download says "no answer, again in 30 s", or "No answer from the instance for … s": the rented machine did not
  answer over SSH for a moment. SMACLE keeps trying by itself; a download that already runs goes on there
  meanwhile. Only after ten minutes without any answer does it give up, and then says so.
- Inference gives no image any more after a few runs that failed ("did not receive output images", or a
  "Global interrupt" line in the console before each job): close Stability Matrix entirely and start it again.
  Stopping and launching the package is not enough (seen on 29 November 2026).
