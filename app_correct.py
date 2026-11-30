import streamlit as st
import qrcode
import random
import string
import io
import base64

import streamlit.components.v1 as components

from PIL import Image, ImageDraw, ImageFont


# --------------------------------------------------
# Streamlit configuration
# --------------------------------------------------

st.set_page_config(
    page_title="Brother Label Maker",
    page_icon="🏷️",
    layout="centered"
)

st.title("🏷️ Brother Label Maker")
st.write("Create and print QR code labels.")


# --------------------------------------------------
# Label dimensions
# 62 mm x 29 mm at approximately 300 DPI
# --------------------------------------------------

LABEL_WIDTH = 732
LABEL_HEIGHT = 343


# --------------------------------------------------
# Generate random code
# Example: 5734W32
# --------------------------------------------------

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


# --------------------------------------------------
# Fonts
# --------------------------------------------------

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


# --------------------------------------------------
# Automatically fit text into available width
# --------------------------------------------------

def fit_font(text, max_width, initial_size, min_size=12):

    size = initial_size

    while size >= min_size:

        font = load_font(size)

        bbox = font.getbbox(text)
        text_width = bbox[2] - bbox[0]

        if text_width <= max_width:
            return font

        size -= 2

    return load_font(min_size)


# --------------------------------------------------
# Create label image
# --------------------------------------------------

def create_label(owner, brand, model, code):

    full_code = f"{owner}-{code}"

    label = Image.new(
        "RGB",
        (LABEL_WIDTH, LABEL_HEIGHT),
        "white"
    )

    draw = ImageDraw.Draw(label)

    # Layout
    qr_size = 210
    qr_x = 507
    qr_y = 66

    text_width = 475

    # Doubled font sizes
    font_brand = fit_font(
        brand,
        text_width,
        84
    )

    font_model = fit_font(
        f"Model: {model}",
        text_width,
        60
    )

    font_code = fit_font(
        full_code,
        text_width,
        54
    )

    # Brand
    draw.text(
        (15, 15),
        brand,
        fill="black",
        font=font_brand
    )

    # Model
    draw.text(
        (15, 125),
        f"Model: {model}",
        fill="black",
        font=font_model
    )

    # Identification code
    draw.text(
        (15, 250),
        full_code,
        fill="black",
        font=font_code
    )

    # --------------------------------------------------
    # Generate QR code
    # --------------------------------------------------

    qr = qrcode.QRCode(
        version=None,
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=6,
        border=2
    )

    qr.add_data(full_code)
    qr.make(fit=True)

    qr_image = qr.make_image(
        fill_color="black",
        back_color="white"
    ).convert("RGB")

    qr_image = qr_image.resize(
        (qr_size, qr_size),
        Image.Resampling.NEAREST
    )

    # QR code on right
    label.paste(
        qr_image,
        (qr_x, qr_y)
    )

    return label, full_code


# --------------------------------------------------
# Form
# --------------------------------------------------

with st.form("label_form"):

    owner = st.text_input(
        "Owner",
        value="Vites"
    )

    brand = st.text_input(
        "Brand"
    )

    model = st.text_input(
        "Model"
    )

    submitted = st.form_submit_button(
        "Generate label"
    )


# --------------------------------------------------
# Generate label
# --------------------------------------------------

if submitted:

    if (
        not owner.strip()
        or not brand.strip()
        or not model.strip()
    ):

        st.error(
            "Please fill in all fields."
        )

    else:

        code = generate_code()

        label_image, full_code = create_label(
            owner.strip(),
            brand.strip(),
            model.strip(),
            code
        )

        st.session_state["label_image"] = label_image
        st.session_state["full_code"] = full_code


# --------------------------------------------------
# Preview and download
# --------------------------------------------------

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
        use_column_width=True
    )

    # Save PNG in memory
    image_buffer = io.BytesIO()

    label_image.save(
        image_buffer,
        format="PNG",
        dpi=(300, 300)
    )

    image_bytes = image_buffer.getvalue()

    st.download_button(
        label="Download label as PNG",
        data=image_bytes,
        file_name=f"{full_code}.png",
        mime="image/png"
    )


# --------------------------------------------------
# Browser printing
# Brother QL-810Wc
# Label size: 62 mm x 29 mm
# --------------------------------------------------

st.subheader("Print label")

if "label_image" in st.session_state:

    label_image = st.session_state["label_image"]

    # Convert image to Base64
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

            @page {{
                size: 62mm 29mm;
                margin: 0mm;
            }}

            html, body {{
                width: 62mm;
                height: 29mm;
                margin: 0;
                padding: 0;
            }}

            .print-button {{
                background: #ff4b4b;
                color: white;
                border: none;
                padding: 12px 30px;
                font-size: 17px;
                font-weight: bold;
                border-radius: 8px;
                cursor: pointer;
            }}

        </style>

    </head>

    <body>

        <button
            class="print-button"
            onclick="printLabel()"
        >
            🖨️ PRINT LABEL
        </button>

        <script>

            function printLabel() {{

                const printWindow = window.open(
                    "",
                    "_blank",
                    "width=800,height=600"
                );

                if (!printWindow) {{

                    alert(
                        "Please allow pop-ups for this website."
                    );

                    return;
                }}

                printWindow.document.open();

                printWindow.document.write(`
                    <!DOCTYPE html>
                    <html>

                    <head>

                        <title>Brother Label</title>

                        <style>

                            @page {{
                                size: 62mm 29mm;
                                margin: 0mm;
                            }}

                            html, body {{
                                width: 62mm;
                                height: 29mm;
                                margin: 0;
                                padding: 0;
                            }}

                            body {{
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

                                * {{
                                    -webkit-print-color-adjust: exact;
                                    print-color-adjust: exact;
                                }}

                            }}

                        </style>

                    </head>

                    <body>

                        <img
                            src="data:image/png;base64,{image_base64}"
                            onload="window.print()"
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
        height=75,
        scrolling=False
    )