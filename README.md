# CP260: Perception (2027)

Your repository for the course. You'll do the labs here, record data with your phone, and, over the term, turn your lab code into a Python package in `src/` that someone else could install and use.

| Folder | What goes in it |
|---|---|
| `labs/` | Lab notebooks. Start with `00-setup-check.ipynb` |
| `src/perception_kit/` | Your package: code you want to reuse moves here from the labs. Rename it once you know what it does |
| `tests/` | Tests for your package (`pytest`) |
| `data/` | Small recordings; large ones go in `data/raw/` (see `data/README.md`) |
| `environment.yml` | The course's Python environment |
| `course-settings/` | JupyterLab settings for the course, installed with the environment. Leave it as it is |

## 1. Install the tools (once)

You need **Git**, **Miniforge** (which provides `conda`), and a GitHub account.

**Windows**
1. Install Miniforge: download `Miniforge3-Windows-x86_64.exe` from https://conda-forge.org/download/ and run it (installing *for just me* is fine).
2. Open **Miniforge Prompt** from the Start menu. Use it for every command below.

**macOS**
1. Open Terminal and run `xcode-select --install` (this provides Git).
2. Download the Miniforge installer for your Mac from https://conda-forge.org/download/ (**arm64** for Apple silicon, M1 and later; **x86_64** for Intel) and run it with `bash Miniforge3-*.sh`. Close and reopen Terminal.

**Linux**
1. Install Git with your package manager (`sudo apt install git` on Ubuntu).
2. Download `Miniforge3-Linux-x86_64.sh` from https://conda-forge.org/download/, run it with `bash Miniforge3-*.sh`, and reopen the terminal. Ubuntu 22.04 or newer is needed for Open3D.

**Check that you are using Miniforge.** Open a new terminal (Miniforge Prompt on Windows) and run `conda info`. *base environment* should be a `miniforge3` folder, and on an Apple-silicon Mac *platform* should be `osx-arm64`. If you already have Anaconda or Miniconda, Miniforge can sit beside it: just make sure `conda info` shows Miniforge's. Run the course's commands with no environment active (`conda deactivate` until no `(name)` shows at the start of the prompt).

## 2. Get your repository

Kriyadhya makes your own private copy of this starter in the course's GitHub organisation, `cp260-2027-perception`. Only you and the course staff can see it, and you use this one repository for the whole course.

1. Open the course page on Kriyadhya. Under **Your repository**, press **Link GitHub** and approve, so Kriyadhya knows your GitHub username. (Make a free GitHub account at https://github.com first if you have none.)
2. Press **Create my repository**. Kriyadhya makes `cp260-2027-<your-github-username>`, and GitHub e-mails you an invitation to it. Accept the invitation, from the e-mail or the link on the course page. Until you do, GitHub won't let you clone it.
3. Copy it to your laptop. The course page shows the exact commands; they look like this:

   ```bash
   git clone https://github.com/cp260-2027-perception/cp260-2027-<your-github-username>.git
   cd cp260-2027-<your-github-username>
   ```

   If Git asks you to sign in, run `gh auth login` after section 3, choose *GitHub.com → HTTPS → Login with a web browser*, and answer **Yes** to *Authenticate Git with your GitHub credentials*. If you were already signed in to `gh`, run `gh auth setup-git` instead.

If you lose the invitation, the course page links to it, and **Send the invitation again** sends a new one.

## 3. Create the course environment

In the repository's folder:

```bash
conda env create -f environment.yml
conda activate cp260-2027
pip install -e . ./course-settings
python -m ipykernel install --user --name cp260-2027 --display-name "CP260 (2027)"
nbstripout --install
```

This takes 5–15 minutes and about 3 GB of disk.
- The `pip install` line installs your own package (`src/perception_kit`, so labs can `import perception_kit`) and the course's JupyterLab settings.
- The `ipykernel` line registers the environment as the **CP260 (2027)** kernel. Course notebooks ask for it by that name, so they run in this environment.
- `nbstripout --install` keeps notebook outputs (plots, printed data) out of your commits, so your history stays readable.

## 4. Start JupyterLab

Every time you work on the course:

```bash
cd <your-repository>
conda activate cp260-2027
jupyter lab
```

Open `labs/00-setup-check.ipynb` and run it. It checks the environment and gets data from your phone.

## 4a. The Kriyadhya tutor

The environment includes the Kriyadhya panel for JupyterLab. Download a lab notebook from the course page on Kriyadhya, put it in `labs/`, and open it. Then open the speech-bubble tab in the right sidebar.

1. **Sign in** once a day: press *Sign in* and approve the link, or paste the connect key from the assignment page.
2. **Ask** about the question you are working on. The panel follows the cell you are in, and the tutor sees your current answer (unsaved edits too). It gives hints, not answers.
3. **Submit** from the panel when you are done. Your answers go to the Kriyadhya server, which grades them; your grade and feedback appear in the panel once they are released. Submitting is the only way to hand in a lab: committing to GitHub (section 6) doesn't submit anything.

If the panel says it needs a newer version: `conda activate cp260-2027`, then `pip install -U jupyterlab-aita`, and restart JupyterLab.

## 4b. Or: VS Code

The labs also run in VS Code, if you prefer it to JupyterLab.

1. Install the **Python** and **Jupyter** extensions (from Microsoft) in VS Code.
2. *File → Open Folder…* and open your repository.
3. Open a notebook, press **Select Kernel** (top right), choose *Python Environments*, then **cp260-2027**. If it isn't listed, run *Python: Select Interpreter* from the command palette (Ctrl+Shift+P, or Cmd+Shift+P on a Mac) and pick the `cp260-2027` environment.

**The tutor.** The side panel from section 4a is for JupyterLab only. In VS Code, open the tutor inside the notebook instead: add a cell at the top of a lab you downloaded from Kriyadhya and run

```python
import aita
aita.panel()
```

It signs in, chats about each question, submits, and shows your grade and feedback, like the JupyterLab panel. It reads the saved notebook, so **save (Ctrl+S, or Cmd+S) before you ask**.

**Git.** Use VS Code's *Source Control* view (the branch icon on the left) instead of JupyterLab's Git panel: press **+** next to a file to stage it, type a message, press **Commit**, then **Sync Changes** to push.

## 5. Your phone

Install one or more of these free apps. phyphox and Sensor Logger work on Android and iPhone:

- **phyphox**: records the accelerometer, gyroscope, magnetometer, light, sound, pressure and GPS. With *Allow remote access* on, a notebook can pull the data over Wi-Fi.
- **Sensor Logger**: records many sensors at once and can push them to your laptop while recording.
- **SensorServer** (Android only): free and open source, with no paid features. It streams any sensor to your laptop at the rate you choose. It is not on the Play Store: install it from [F-Droid](https://f-droid.org/packages/github.umer0586.sensorserver/) or its [GitHub releases](https://github.com/umer0586/SensorServer/releases).

Some Sensor Logger settings, such as the sampling rate, need its paid subscription. You don't need them for this course: phyphox and SensorServer are free.

Not every phone has every sensor. phyphox lists what yours has. If a lab needs a sensor your phone lacks, use the sample data the lab provides.

The phone and laptop must be on the same network. If campus Wi-Fi doesn't let them reach each other, turn on your phone's hotspot and connect the laptop to it. On Windows, allow Python through the firewall when asked.

## 6. Saving your work

Your repository is already connected to GitHub: you cloned it in step 2, and the folder JupyterLab opens in is that repository. Work on the `main` branch; you don't need to create a branch.

**Committing is not submitting.** GitHub keeps your work safe and shows your progress; Kriyadhya grades only what you submit from its panel (section 4a). Do both: submit each lab from the panel by its deadline, and commit and push as you go.

Commit often, and push at the end of every session. In JupyterLab's Git panel (the Git icon in the left sidebar):

1. Under *Changed*, press **+** next to each file you want to save (or **+** on the *Changed* heading for all of them). They move to *Staged*.
2. Type a short summary at the bottom, such as "Lab 1: filter the accelerometer signal", and press **Commit**.
   **Commit** stays grey until there is at least one file under *Staged* and a summary. Save the notebook first (Ctrl+S, or Cmd+S on a Mac): the panel lists saved changes only. Only running cells doesn't count as a change, because outputs are left out of commits (section 3); edit something, such as a cell you wrote, for the notebook to appear under *Changed*.
   If a window says *Notebook outputs detected*, choose **Keep Outputs & Commit**. Outputs stay out of the commit anyway (nbstripout, section 3); *Clean & Commit* would also erase them from your open notebook. The course environment turns this question off; you only see it in an environment created before that change (fix: `pip install ./course-settings`, then restart JupyterLab).
3. Press the **push** button (the cloud with an up arrow) at the top of the panel. The first push may ask you to sign in; if it fails, run `gh auth login` in a terminal once, then push again.

The same from a terminal:

```bash
git add labs/01-*.ipynb src/
git commit -m "Lab 1: filter the accelerometer signal"
git push
```

Your repository is private: only you and the course staff can see it. Don't copy code from other students' repositories, and don't make yours public before the course ends.

## 7. From labs to software

When a function in a lab is worth keeping (a filter, a calibration, a loader for a recording), move it into `src/perception_kit/`, import it in the lab, and add a test in `tests/`. Run the tests with:

```bash
pytest
```

**Optional: pair a notebook with a script.** In JupyterLab, open the command palette (Ctrl+Shift+C) and choose *Pair Notebook with percent Script*. Jupytext then keeps a `.py` copy of the notebook beside it, updated on every save. Commit both: the `.py` file shows readable changes on GitHub, and code is easy to move from it into `src/`.

By the end of the course, `src/` should be a package someone else can install with `pip install git+https://github.com/...`, with a README that explains what it does.

## Getting course updates

Your repository is a copy of the course's starter repository, not linked to it. New labs come from the course in Kriyadhya.

**New packages.** When the course environment changes, Kriyadhya updates `environment.yml` in your repository on GitHub. Bring it to your laptop and update the environment:

```bash
git pull
conda activate cp260-2027
conda env update -f environment.yml --prune
```

Don't edit `environment.yml` yourself: the course's version replaces it.

**Other starter files.** When the course changes another starter file (a fix to `src/perception_kit/phone.py`, say), the announcement names the files; copy them from the starter like this.

Once, in your repository:

```bash
git remote add starter https://github.com/cp260-2027-perception/cp260-2027-starter.git
```

Each time:

```bash
git fetch starter
git checkout starter/main -- src/perception_kit/phone.py    # the files the announcement names
git commit -m "Course update: phone.py"
```

This replaces those files with the course's version. Don't use it on files you have changed yourself.

## If the installation fails

- Read the last lines of the error and search for them; then ask on the course page, with the error text and your operating system.
- If your laptop is too slow or the install won't work, ask for an account on the course's shared JupyterHub. It has the same environment and the Kriyadhya panel.
- `Found conflicts! Looking for incompatible packages` or `UnsatisfiableError`: the `conda` you are running is not Miniforge's, usually an older Anaconda or Miniconda. Run `conda info` and check two lines: *base environment* should be a `miniforge3` folder, and *platform* should be `osx-arm64` on an Apple-silicon Mac (M1 and later; `osx-64` there means an Intel conda running under Rosetta). If either is wrong, install Miniforge as in step 1, open a new terminal, and create the environment again. Your other conda can stay; the new terminal uses Miniforge.
- `CondaValueError: prefix already exists`: the `cp260-2027` environment is already there, perhaps from an earlier attempt that stopped halfway. Bring it up to date instead: `conda env update -f environment.yml --prune`. To start from scratch, remove it first: `conda env remove -n cp260-2027`.
- `git clone` or `git push` says *repository not found*, though you can open your repository on GitHub: Git is using a GitHub login your laptop saved earlier for another account (on a Mac, in the keychain). Run `gh auth setup-git`, then forget the old login with `printf "protocol=https\nhost=github.com\n\n" | git credential reject`, and try again.
- If a notebook says *Kernel not found* or asks you to pick one, choose **CP260 (2027)**. If that isn't in the list, run the `ipykernel` line from step 3 again.
- If you know Docker, the repository also has a `Dockerfile` with the same environment (see the comments at its top).
