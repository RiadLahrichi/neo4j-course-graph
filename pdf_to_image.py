# pymupdf
import fitz

# open the pdf file
doc = fitz.open("BSCSC_Course-Sequence_Catalog 2023-2025_Dec_2023.pdf")



# loop  pages
for i, page in enumerate(doc):
    #  200 DPI + pixmap
    pix = page.get_pixmap(dpi=250)

    # save as PNG image
    pix.save(f"page{i + 1}.png")