# Automatic Image Captioning 🌅

A small web app that reads a web page, finds all its images and writes a
one-line, newspaper-style caption for each one. You paste a link, and you get
back a CSV file with the image URLs and their captions.

It uses the [SmolVLM-256M-Instruct](https://huggingface.co/HuggingFaceTB/SmolVLM-256M-Instruct)
model, which is small enough to run on a normal laptop CPU. No API key is needed.

Started as a project for my Python studies with IBM, then polished for GitHub.

![Screenshot of the app](static/screenshot.jpeg)

## How it works

1. You paste the link of a web page into the Gradio interface
2. The page is downloaded with `requests` and its `<img>` tags are found with `BeautifulSoup`
3. Each image is downloaded and checked. These are skipped:
   - duplicates (the same image URL used several times on the page)
   - SVG files (they are not pixel images)
   - images smaller than 150 px (icons, logos)
   - images that cannot be downloaded or opened
4. Transparent images are placed on a white background, as a browser would show them
5. The model writes a caption for each remaining image
6. The results are saved in `captions.csv` (columns: `URL`, `Caption`) and offered for download

If something goes wrong with a single image, it is skipped and the run continues.
If no image can be captioned, you get a clear message instead of an empty file.

## What's inside

```
static/                   # folder with screenshot
automatic_captioning.py   # the Python app with Gradio interface
requirements.txt          # the packages needed to run the app
README.md                 # this file
LICENSE                   # Apache 2.0
.gitignore                # files that Git should ignore
```

## Run it yourself

You need Python 3.10 or newer.

```bash
git clone https://github.com/JustF-it/Automatic-Image-Captioning.git
cd Automatic-Image-Captioning

python3 -m venv .venv            # Windows: python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt

python automatic_captioning.py
```

If `python3 -m venv` fails (common on Debian/Ubuntu and in cloud environments),
delete the broken folder with `rm -rf .venv`, then either install the venv module
with `sudo apt install python3-venv`, or use virtualenv instead:

```bash
python3 -m pip install --user virtualenv
python3 -m virtualenv .venv
```
Then continue from the `source .venv/bin/activate` line above.

The model is downloaded from Hugging Face the first time you run the app,
so the first start takes a little longer.

Open the local address printed in the terminal (usually `http://127.0.0.1:7860`),
paste a link and click **Submit**.

You'll see a progress bar while the images are processed, 
and the CSV appears when it's finished.

The settings (default link, minimum image size, prompt, model) are at the top
of `automatic_captioning.py`.

## Stop the app

The model is loaded once, when the app starts, and it stays in memory for as
long as the app is running. Closing the browser tab does **not** stop it.

To stop the app and free the memory:

1. Go to the terminal where you started it
2. Press `Ctrl+C`
3. If you used a virtual environment, type `deactivate` to leave it

To use the app again, just run `python automatic_captioning.py` again. The model
is already saved on your computer, so it won't be downloaded a second time.

## Output

`captions.csv`, one row per captioned image:

| URL | Caption |
|---|---|
| https://example.com/image.jpg | Caption written by the model |

## Notes and limitations

- On a CPU, a page with many images can take several minutes.
- The model is small, so captions can contain mistakes. Treat them as drafts.
- `captions.csv` is overwritten every time you run the app.
- Please scrape responsibly: respect each site's terms of use and keep the number
  of requests low. Images on Wikipedia have their own licences, so check them
  before reusing any image.

## License

Apache 2.0. See [LICENSE](LICENSE).
