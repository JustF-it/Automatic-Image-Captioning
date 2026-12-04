"""
Automatic image captioning with a Gradio interface.

Paste the link of a web page: the app finds all its images, writes a one-line
caption for each one (using the SmolVLM-256M model) and gives you back a
captions.csv file.
"""

from io import BytesIO
from urllib.parse import urljoin

import gradio as gr
import pandas as pd
import requests
import torch
from bs4 import BeautifulSoup
from PIL import Image
from transformers import AutoProcessor, AutoModelForImageTextToText

# Settings
DEFAULT_URL = "https://en.wikipedia.org/wiki/Python_(programming_language)"
OUTPUT_FILE = "captions.csv"
MIN_SIZE = 150  # skip images smaller than this (pixels), e.g. icons and logos
HEADERS = {"User-Agent": "JustF-it-automatic-captioning/1.0"}
MODEL_ID = "HuggingFaceTB/SmolVLM-256M-Instruct"
PROMPT = (
    "Write a one-line newspaper-style caption for this image. "
    "Describe the main subject, the setting, and any clearly visible text in one sentence."
)

# Load the model (once, when the app starts)
try:
    processor = AutoProcessor.from_pretrained(MODEL_ID)
    model = AutoModelForImageTextToText.from_pretrained(MODEL_ID, dtype=torch.float32)
    model.eval()  # CPU, so float32 is the best choice

except (OSError, RuntimeError) as e:
    raise SystemExit(f"Could not load the model: {e}")


def caption_image(image):
    """Return a one-line caption for a PIL image."""
    messages = [
        {
            "role": "user",
            "content": [
                {"type": "image"},
                {"type": "text", "text": PROMPT},
            ],
        }
    ]
    prompt = processor.apply_chat_template(messages, add_generation_prompt=True)
    inputs = processor(text=prompt, images=[image], return_tensors="pt", do_image_splitting=False)

    with torch.inference_mode():
        output_ids = model.generate(**inputs, max_new_tokens=60)

    decoded = processor.batch_decode(output_ids, skip_special_tokens=True)[0]

    # The decoded text includes the whole chat, so keep only the answer
    return decoded.split("Assistant:")[-1].strip()


def generate_captions(url, progress=gr.Progress()):
    """Caption all the images of the page at `url` and return the path of the csv file."""

    # Check the link and download the page
    url = (url or "").strip()
    if not url.startswith(("http://", "https://")):
        raise gr.Error("Please enter a link starting with http:// or https://")

    try:
        response = requests.get(url, headers=HEADERS, timeout=20)
        response.raise_for_status()

    except requests.RequestException as e:
        raise gr.Error(f"Could not open the page: {e}")

    soup = BeautifulSoup(response.text, "html.parser")
    img_elements = soup.find_all("img")
    print(f"Found {len(img_elements)} <img> tags")

    # Initialize the lists that will contain the items
    url_list = []
    caption_list = []

    # Initialize the set to check for duplicates on the same page
    img_set = set()

    # Caption every image and save the results
    for idx, img_element in enumerate(img_elements, start=1):
        progress(idx / len(img_elements), desc=f"Image {idx}/{len(img_elements)}")

        # Find the image address (some pages use data-src or srcset instead of src)
        img_url = img_element.get("src") or img_element.get("data-src")

        if not img_url and img_element.has_attr("srcset"):
            img_url = img_element["srcset"].split()[0]

        if not img_url:
            print(f"[{idx}/{len(img_elements)}] Skipping: no image URL found")
            continue

        # Turn relative links into full URLs
        img_url = urljoin(url, img_url)

        if img_url in img_set:
            print(f"[{idx}/{len(img_elements)}] Skipping: duplicate image")
            continue

        img_set.add(img_url)

        print(f"[{idx}/{len(img_elements)}] Trying {img_url}", flush=True)

        try:
            response_img = requests.get(img_url, headers=HEADERS, timeout=20)
            response_img.raise_for_status()

            content_type = response_img.headers.get("Content-Type", "")

            # Skip SVGs
            if "svg" in content_type:
                print(f"[{idx}] Skipping SVG: {img_url}")
                continue

            # Load the image, using a white background to handle images with transparencies
            img = Image.open(BytesIO(response_img.content)).convert("RGBA")
            background = Image.new("RGBA", img.size, "white")
            image = Image.alpha_composite(background, img).convert("RGB")

            # Skip images that are likely to be too small or icons
            if image.width < MIN_SIZE or image.height < MIN_SIZE:
                print(f"[{idx}] Skipping small image ({image.width}x{image.height}): {img_url}")
                continue

            caption = caption_image(image)

            url_list.append(img_url)
            caption_list.append(caption)

            print(f"[{idx}] Caption added", flush=True)

        except (OSError, requests.RequestException) as e:
            print(f"[{idx}] Skipping: {e}", flush=True)

        except ValueError as e:
            print(f"[{idx}] Skipping for bad input: {e}")

        except Exception as e:
            print(f"[{idx}] Generic error: {e}")

    # Stop with a clear message if nothing was captioned
    if not url_list:
        raise gr.Error("No suitable images found on this page.")

    # Save the data in a CSV
    data = {
        "URL": url_list,
        "Caption": caption_list
    }
    df = pd.DataFrame(data)
    df.to_csv(OUTPUT_FILE, index=False)

    return OUTPUT_FILE


# Gradio interface
demo = gr.Interface(
    fn=generate_captions,
    inputs=gr.Textbox(label="Page link", value=DEFAULT_URL),
    outputs=gr.File(label="Captions file"),
    title="Automatic image captioning",
    description=(
        "Paste the link of a web page and download "
        "a CSV file with a caption for each image."
    ),
)

if __name__ == "__main__":
    demo.launch()
