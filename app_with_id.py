import streamlit as st
import qrcode
import random
import string
import io
import base64
import json
import os

from google import genai
from google.genai import types

from PIL import Image, ImageDraw, ImageFont, ImageOps
from pillow_heif import register_heif_opener

import streamlit.components.v1 as components


# ==================================================
# IMAGE FORMAT SUPPORT
# ==================================================

register_heif_opener()


# ==================================================
# STREAMLIT CONFIGURATION
# ==================================================

st.set_page_config(
    page_title="Brother Label Maker",
    page_icon="🏷️",
    layout="centered"
)

st.title("🏷️ Brother Label Maker")
st.write("Create and print QR code labels.")


# ==================================================
# GEMINI API CONFIGURATION
# ==================================================

def get_gemini_api_key():

    try:
        api_key = st.secrets.get("GEMINI_API_KEY")
    except Exception:
        api_key = None

    if not api_key:
        api_key = os.getenv("GEMINI_API_KEY")

    return api_key


GEMINI_API_KEY = get_gemini_api_key()


# ==================================================
# LABEL DIMENSIONS
# 62 mm x 29 mm at approximately 300 DPI
# ==================================================

LABEL_WIDTH = 732
LABEL_HEIGHT = 343


# ==================================================
# GENERATE RANDOM IDENTIFICATION CODE
# Example: 5734W32
# ==================================================

def generate_code():

    numbers1 = ''.join(
        random.choices(string.digits, k=4)
    )

    letter = random.choice(
        string.ascii_uppercase
    )

    numbers2 = ''.join(
        random.choices(string.digits, k=2)
    )

    return numbers1 + letter + numbers2


# ==================================================
# CONVERT IMAGE TO JPEG FOR GEMINI
# Supports HEIC, HEIF, TIFF, BMP, GIF, etc.
# ==================================================

def convert_image_for_gemini(uploaded_file):

    uploaded_file.seek(0)

    image = Image.open(uploaded_file)

    # Use first frame for animated images
    image.seek(0)

    # Correct smartphone image orientation
    image = ImageOps.exif_transpose(image)

    # Handle transparency
    if image.mode in ("RGBA", "LA"):

        background = Image.new(
            "RGB",
            image.size,
            "white"
        )

        background.paste(
            image,
            mask=image.getchannel("A")
        )

        image = background

    elif image.mode == "P":

        image = image.convert("RGBA")

        background = Image.new(
            "RGB",
            image.size,
            "white"
        )

        background.paste(
            image,
            mask=image.getchannel("A")
        )

        image = background

    else:

        image = image.convert("RGB")

    # Convert to JPEG
    buffer = io.BytesIO()

    image.save(
        buffer,
        format="JPEG",
        quality=95
    )

    uploaded_file.seek(0)

    return buffer.getvalue()


# ==================================================
# GEMINI DEVICE IDENTIFICATION
# ==================================================

def identify_device_with_gemini(uploaded_file):

    if not GEMINI_API_KEY:

        raise ValueError(
            "GEMINI_API_KEY is missing. "
            "Configure Streamlit secrets or an environment variable."
        )

    client = genai.Client(
        api_key=GEMINI_API_KEY
    )

    image_bytes = convert_image_for_gemini(
        uploaded_file
    )

    prompt = """
    Analyze this device photograph or manufacturer label.

    Extract the following information:

    - brand
    - model
    - device_type
    - serial_number
    - product_name
    - specifications

    Rules:
    - Only extract information supported by the image.
    - Do not invent serial numbers or specifications.
    - Use an empty string when information is unavailable.
    - Specifications should be a short summary.
    - Carefully distinguish model numbers from serial numbers.
    - Return valid JSON only.

    Expected JSON structure:

    {
        "brand": "",
        "model": "",
        "device_type": "",
        "serial_number": "",
        "product_name": "",
        "specifications": ""
    }
    """

    response = client.models.generate_content(

        model="gemini-3.8-flash",

        contents=[

            prompt,

            types.Part.from_bytes(
                data=image_bytes,
                mime_type="image/jpeg"
            )

        ],

        config={
            "response_mime_type": "application/json"
        }
    )

    return json.loads(response.text)


# ==================================================
# FONT LOADING
# ==================================================

def load_font(size):

    possible_fonts = [

        "/System/Library/Fonts/Supplemental/Arial.ttf",

        "/System/Library/Fonts/Helvetica.ttc",

        "arial.ttf",

        "Arial.ttf",

        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"

    ]

    for font_path in possible_fonts:

        try:

            return ImageFont.truetype(
                font_path,
                size
            )

        except OSError:

            pass

    return ImageFont.load_default()


# ==================================================
# AUTOMATICALLY FIT TEXT INTO AVAILABLE WIDTH
# ==================================================

def fit_font(
    text,
    max_width,
    initial_size,
    min_size=12
):

    size = initial_size

    while size >= min_size:

        font = load_font(size)

        bbox = font.getbbox(text)

        text_width = bbox[2] - bbox[0]

        if text_width <= max_width:

            return font

        size -= 2

    return load_font(min_size)


# ==================================================
# CREATE LABEL IMAGE
# ==================================================

def create_label(
    owner,
    brand,
    model,
    device_type,
    serial_number,
    code
):

    full_code = f"{owner}-{code}"

    label = Image.new(
        "RGB",
        (LABEL_WIDTH, LABEL_HEIGHT),
        "white"
    )

    draw = ImageDraw.Draw(label)

    qr_size = 210
    qr_x = 507
    qr_y = 66

    text_width = 475

    # Fonts
    font_brand = fit_font(
        brand,
        text_width,
        70
    )

    font_model = fit_font(
        f"Model: {model}",
        text_width,
        48
    )

    font_type = fit_font(
        f"Type: {device_type}",
        text_width,
        36
    )

    font_serial = fit_font(
        f"S/N: {serial_number}",
        text_width,
        32
    )

    font_code = fit_font(
        full_code,
        text_width,
        40
    )

    # Brand
    draw.text(
        (15, 10),
        brand,
        fill="black",
        font=font_brand
    )

    # Model
    draw.text(
        (15, 95),
        f"Model: {model}",
        fill="black",
        font=font_model
    )

    # Device type
    draw.text(
        (15, 165),
        f"Type: {device_type}",
        fill="black",
        font=font_type
    )

    # Serial number
    draw.text(
        (15, 215),
        f"S/N: {serial_number}",
        fill="black",
        font=font_serial
    )

    # Identification code
    draw.text(
        (15, 275),
        full_code,
        fill="black",
        font=font_code
    )

    # QR code containing complete device information
    qr_data = {

        "identifier": full_code,
        "owner": owner,
        "brand": brand,
        "model": model,
        "device_type": device_type,
        "serial_number": serial_number

    }

    qr = qrcode.QRCode(

        version=None,

        error_correction=qrcode.constants.ERROR_CORRECT_M,

        box_size=6,

        border=2

    )

    qr.add_data(
        json.dumps(qr_data, ensure_ascii=False)
    )

    qr.make(
        fit=True
    )

    qr_image = qr.make_image(

        fill_color="black",

        back_color="white"

    ).convert("RGB")

    qr_image = qr_image.resize(

        (qr_size, qr_size),

        Image.Resampling.NEAREST

    )

    label.paste(
        qr_image,
        (qr_x, qr_y)
    )

    return label, full_code


# ==================================================
# DEVICE IMAGE UPLOAD
# ==================================================

st.subheader("📷 Device identification")

uploaded_file = st.file_uploader(

    "Upload a picture of your device or its nameplate",

    type=[

        "jpg",
        "jpeg",
        "png",
        "webp",
        "heic",
        "heif",
        "bmp",
        "tif",
        "tiff",
        "gif"

    ]

)


# ==================================================
# IMAGE PREVIEW AND GEMINI IDENTIFICATION
# ==================================================

if uploaded_file:

    try:

        uploaded_file.seek(0)

        preview_image = Image.open(
            uploaded_file
        )

        preview_image.seek(0)

        preview_image = ImageOps.exif_transpose(
            preview_image
        )

        st.image(

            preview_image,

            caption=f"Uploaded device: {uploaded_file.name}",

            width=300

        )

        uploaded_file.seek(0)

    except Exception as e:

        st.error(
            f"Unable to open image: {e}"
        )

    if st.button(
        "✨ Identify device with Gemini"
    ):

        with st.spinner(
            "Gemini is analysing your device..."
        ):

            try:

                device_info = identify_device_with_gemini(
                    uploaded_file
                )

                for field in [

                    "brand",
                    "model",
                    "device_type",
                    "serial_number",
                    "product_name",
                    "specifications"

                ]:

                    st.session_state[field] = device_info.get(
                        field,
                        ""
                    )

                st.success(
                    "Device identification completed!"
                )

                st.rerun()

            except Exception as e:

                st.error(
                    f"Gemini identification failed: {e}"
                )


# ==================================================
# DEVICE INFORMATION FORM
# ==================================================

st.subheader("📝 Device information")

with st.form("label_form"):

    owner = st.text_input(
        "Owner",
        value="Vites"
    )

    brand = st.text_input(
        "Brand",
        key="brand"
    )

    model = st.text_input(
        "Model",
        key="model"
    )

    device_type = st.text_input(
        "Device type",
        key="device_type"
    )

    serial_number = st.text_input(
        "Serial number",
        key="serial_number"
    )

    submitted = st.form_submit_button(
        "Generate label"
    )


# ==================================================
# GENERATE LABEL
# ==================================================

if submitted:

    if (
        not owner.strip()
        or not brand.strip()
        or not model.strip()
    ):

        st.error(
            "Please fill in Owner, Brand and Model."
        )

    else:

        code = generate_code()

        label_image, full_code = create_label(

            owner.strip(),

            brand.strip(),

            model.strip(),

            device_type.strip(),

            serial_number.strip(),

            code

        )

        st.session_state["label_image"] = label_image

        st.session_state["full_code"] = full_code


# ==================================================
# LABEL PREVIEW AND DOWNLOAD
# ==================================================

if "label_image" in st.session_state:

    label_image = st.session_state["label_image"]

    full_code = st.session_state["full_code"]

    st.success(
        f"Generated code: {full_code}"
    )

    st.subheader("Label preview")

    st.image(

        label_image,

        caption=full_code,

        use_container_width=True

    )

    image_buffer = io.BytesIO()

    label_image.save(

        image_buffer,

        format="PNG",

        dpi=(300, 300)

    )

    image_bytes = image_buffer.getvalue()

    st.download_button(

        label="⬇️ Download label as PNG",

        data=image_bytes,

        file_name=f"{full_code}.png",

        mime="image/png"

    )


# # ==================================================
# # BROWSER PRINTING
# # Brother QL-810Wc
# # Label size: 62 mm x 29 mm
# # ==================================================

# st.subheader("🖨️ Print label")

# if "label_image" in st.session_state:

#     label_image = st.session_state["label_image"]

#     buffer = io.BytesIO()

#     label_image.save(

#         buffer,

#         format="PNG",

#         dpi=(300, 300)

#     )

#     image_base64 = base64.b64encode(
#         buffer.getvalue()
#     ).decode("utf-8")

#     print_html = f"""

#     <!DOCTYPE html>

#     <html>

#     <head>

#         <meta charset="UTF-8">

#         <style>

#             @page {{
#                 size: 62mm 29mm;
#                 margin: 0mm;
#             }}

#             html, body {{
#                 width: 62mm;
#                 height: 29mm;
#                 margin: 0;
#                 padding: 0;
#             }}

#             .print-button {{
#                 background: #ff4b4b;
#                 color: white;
#                 border: none;
#                 padding: 12px 30px;
#                 font-size: 17px;
#                 font-weight: bold;
#                 border-radius: 8px;
#                 cursor: pointer;
#             }}

#         </style>

#     </head>

#     <body>

#         <button
#             class="print-button"
#             onclick="printLabel()"
#         >
#             🖨️ PRINT LABEL
#         </button>

#         <script>

#             function printLabel() {{

#                 const printWindow = window.open(
#                     "",
#                     "_blank",
#                     "width=800,height=600"
#                 );

#                 if (!printWindow) {{

#                     alert(
#                         "Please allow pop-ups for this website."
#                     );

#                     return;

#                 }}

#                 printWindow.document.open();

#                 printWindow.document.write(`

#                     <!DOCTYPE html>

#                     <html>

#                     <head>

#                         <title>Brother Label</title>

#                         <style>

#                             @page {{
#                                 size: 62mm 29mm;
#                                 margin: 0mm;
#                             }}

#                             html, body {{
#                                 width: 62mm;
#                                 height: 29mm;
#                                 margin: 0;
#                                 padding: 0;
#                             }}

#                             body {{
#                                 overflow: hidden;
#                             }}

#                             img {{
#                                 display: block;
#                                 width: 62mm;
#                                 height: 29mm;
#                                 margin: 0;
#                                 padding: 0;
#                             }}

#                             @media print {{

#                                 * {{
#                                     -webkit-print-color-adjust: exact;
#                                     print-color-adjust: exact;
#                                 }}

#                             }}

#                         </style>

#                     </head>

#                     <body>

#                         <img
#                             src="data:image/png;base64,{image_base64}"
#                             onload="window.print()"
#                         >

#                     </body>

#                     </html>

#                 `);

#                 printWindow.document.close();

#             }}

#         </script>

#     </body>

#     </html>

#     """

#     components.html(

#         print_html,

#         height=75,

#         scrolling=False

    # )

# ==================================================
# PRINTING
# Brother QL-810Wc
# 62 mm continuous roll
# Label length: 29 mm
# ==================================================

st.subheader("🖨️ Print your label")

if "label_image" in st.session_state:

    label_image = st.session_state["label_image"]

    # Convert label to Base64
    buffer = io.BytesIO()

    label_image.save(
        buffer,
        format="PNG",
        dpi=(300, 300)
    )

    image_base64 = base64.b64encode(
        buffer.getvalue()
    ).decode("utf-8")

    print_html = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="UTF-8">

        <style>
            body {{
                font-family: Arial, sans-serif;
                text-align: center;
                margin: 10px;
            }}

            .print-button {{
                display: block;
                width: 100%;
                padding: 15px;
                margin: 10px 0;
                border: none;
                border-radius: 8px;
                color: white;
                font-size: 16px;
                font-weight: bold;
                cursor: pointer;
            }}

            .computer {{
                background: #2878c8;
            }}

            .iphone {{
                background: #16a34a;
            }}
        </style>
    </head>

    <body>

        <button
            class="print-button computer"
            onclick="printLabel()"
        >
            🖥️ PRINT FROM COMPUTER
        </button>

        <button
            class="print-button iphone"
            onclick="printLabel()"
        >
            📱 PRINT FROM IPHONE
        </button>

        <script>

            function printLabel() {{

                // Open print window directly from user action
                const printWindow = window.open(
                    "",
                    "_blank"
                );

                if (!printWindow) {{

                    alert(
                        "Please allow pop-ups for this website."
                    );

                    return;
                }}

                const imageData =
                    "data:image/png;base64,{image_base64}";

                printWindow.document.open();

                printWindow.document.write(`

                    <!DOCTYPE html>

                    <html>

                    <head>

                        <meta charset="UTF-8">

                        <title>Brother Label</title>

                        <meta name="viewport"
                              content="width=device-width,
                                       initial-scale=1">

                        <style>

                            @page {{
                                size: 62mm 29mm;
                                margin: 0;
                            }}

                            html, body {{
                                width: 62mm;
                                height: 29mm;
                                margin: 0;
                                padding: 0;
                                overflow: hidden;
                            }}

                            img {{
                                display: block;
                                width: 62mm;
                                height: 29mm;
                                margin: 0;
                                padding: 0;
                            }}

                            @media print {{

                                html, body {{
                                    width: 62mm;
                                    height: 29mm;
                                    margin: 0;
                                    padding: 0;
                                }}

                                * {{
                                    -webkit-print-color-adjust: exact;
                                    print-color-adjust: exact;
                                }}

                            }}

                        </style>

                    </head>

                    <body>

                        <img
                            id="label"
                            src="${{imageData}}"
                            onload="
                                window.focus();
                                window.print();
                            "
                        >

                    </body>

                    </html>

                `);

                printWindow.document.close();

            }}

        </script>

    </body>
    </html>
    """

    components.html(
        print_html,
        height=140,
        scrolling=False
    )

else:

    st.info(
        "Generate a label first to enable printing."
    )
