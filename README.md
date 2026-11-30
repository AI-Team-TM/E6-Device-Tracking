# Brother Label Maker

A small Python/Streamlit proof of concept for generating QR-code device labels and printing them with a Brother QL-810Wc label printer.

## Features

- Enter the owner, device brand, and model.
- Generate a random device identifier.
- Create a 62 × 29 mm label containing the brand, model, identifier, and a QR code.
- Preview and download the label as a PNG image.
- Open a browser print window with the label formatted for the selected label size.

## Requirements

- Python 3.9 or later
- A Brother QL-810Wc label printer (for physical printing)
- The computer running the app and the printer should have access to the relevant network/printer setup.

## Installation

Clone the repository, then install the dependencies:

```bash
pip install -r requirements.txt
```

## Run the application

Save the application code as `app_correct.py` or `app_with_id.py`, then run:

```bash
streamlit run [file_name]
```

Open the local URL shown in the terminal by Streamlit.

## Printing

Generate a label and click **PRINT LABEL**. The app opens a browser print window containing the label at 62 × 29 mm. Select the Brother QL-810Wc in the browser's print dialog and check the printer settings and media size before printing.

The application prepares the label in the browser; it does not automatically discover or select the printer, nor does it send a proprietary printer command directly over the network.

## Notes

This project is a proof of concept. The generated identifier is random and is not checked against a database for duplicates. For production use, identifiers should be stored and validated by the main application.
