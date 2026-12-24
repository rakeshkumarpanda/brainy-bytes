# Chapter 6.6: reading text, codes and documents. The OCR pipeline, text detection (EAST, CRAFT, DBNet),
# recognition with CRNN and CTC, Tesseract, EasyOCR, PaddleOCR and TrOCR, character error rate, barcodes and
# QR codes, document AI, cheques and ID scanning.
# Sources: Graves et al. ICML 2006 (CTC), Shi, Bai and Yao 2015 (CRNN, arXiv 1507.05717), Zhou et al. CVPR 2017 (EAST),
# Baek et al. CVPR 2019 (CRAFT), Liao et al. AAAI 2020 (DBNet), Li et al. 2021 (TrOCR, arXiv 2109.10282),
# github.com/tesseract-ocr/tesseract/releases (5.5.4, 28 October 2026), en.wikipedia.org/wiki/Tesseract_(software),
# pypi.org/project/paddleocr (3.8.0, 3 December 2026), paddleocr.ai quick start, pypi.org/project/easyocr (1.7.2),
# huggingface.co/docs/transformers/model_doc/trocr, docs.opencv.org (QRCodeDetector, barcode.BarcodeDetector, 4.8+),
# keyence.com QR code basics (Denso Wave 1994, levels L 7%, M 15%, Q 25%, H 30%), gs1.org check digit method,
# ICAO 9303 / en.wikipedia.org/wiki/Machine-readable_passport (7, 3, 1 weights), en.wikipedia.org/wiki/Cheque_Truncation_System,
# gov.uk letter from the Biometrics and Surveillance Camera Commissioner on ANPR risks (5 October 2023).
from cvkit import Kit, fx, fxs, frac, sqrt, mat, ladder, scene, note, deep, table, steps, code, viz, eq, setup, lab, local

K = Kit()

K.code('ctcgreedy', r'''
# Greedy CTC decoding. Take the best symbol per frame, merge repeats, then drop the blanks
frames = input("Best symbol per frame, '-' is the blank (try hh-e-ll-ll-oo-): ").strip()

out, prev = [], None
for t, ch in enumerate(frames):
    if ch == prev:
        action = "repeat, merge"
    elif ch == "-":
        action = "blank, drop"
    else:
        action = "keep"
        out.append(ch)
    prev = ch
    print(f"frame {t:2d}  {ch}  {action}")
print("text:", "".join(out))

no_blank = []
for ch in frames.replace("-", ""):
    if not no_blank or no_blank[-1] != ch:
        no_blank.append(ch)
print("same frames with no blank symbol:", "".join(no_blank))
''', stdin='hh-e-ll-ll-oo-\n')

K.code('ctcsum', r'''
# CTC loss by brute force: list every frame string that collapses to the word and add their probabilities
from itertools import product
from math import log

word = input("Word to score (try ab): ").strip()
# probabilities from a tiny network: one row per frame, for blank, a and b
probs = [{"-": 0.5, "a": 0.4, "b": 0.1},
         {"-": 0.3, "a": 0.5, "b": 0.2},
         {"-": 0.4, "a": 0.1, "b": 0.5},
         {"-": 0.6, "a": 0.1, "b": 0.3}]

def collapse(s):
    out, prev = [], None
    for ch in s:
        if ch != prev and ch != "-":
            out.append(ch)
        prev = ch
    return "".join(out)

total = 0.0
for path in product("-ab", repeat=len(probs)):
    if collapse(path) == word:
        p = 1.0
        for t, ch in enumerate(path):
            p *= probs[t][ch]
        total += p
        print("".join(path), round(p, 4))
print("P(word) =", round(total, 4))
if total > 0:
    print("CTC loss = -log P =", round(-log(total), 4))
''', stdin='ab\n', long=True)

K.code('cer', r'''
# Character error rate (CER) and word error rate (WER) with edit distance
def edits(a, b):
    prev = list(range(len(b) + 1))
    for i in range(1, len(a) + 1):
        cur = [i]
        for j in range(1, len(b) + 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (a[i - 1] != b[j - 1])))
        prev = cur
    return prev[-1]

truth = input("True text: ")
read = input("OCR output: ")
c = edits(truth, read)
w = edits(truth.split(), read.split())
print("character edits:", c, " CER =", round(100 * c / len(truth), 1), "%")
print("word edits:", w, " WER =", round(100 * w / len(truth.split()), 1), "%")
''', stdin='Pay 2500\nPay 25O0\n')

K.code('checkdigit', r'''
# Two check digits that catch OCR mistakes: EAN-13 on shop barcodes and the ICAO passport MRZ
def ean13(first12):
    s = sum(int(d) * (3 if i % 2 else 1) for i, d in enumerate(first12))
    return (10 - s % 10) % 10

def mrz(field):
    val = lambda ch: 0 if ch == "<" else int(ch) if ch.isdigit() else ord(ch) - ord("A") + 10
    return sum(val(ch) * (7, 3, 1)[i % 3] for i, ch in enumerate(field)) % 10

code = input("First 12 digits of a barcode (try 629104150021): ").strip()
print("EAN-13 check digit:", ean13(code), " full code:", code + str(ean13(code)))
field = input("MRZ field, for example a birth date YYMMDD (try 520727): ").strip().upper()
print("MRZ check digit:", mrz(field))
''', stdin='629104150021\n520727\n')

L_TESS = r'''
# Tesseract from Python. Install the engine first (see the setup box), then: pip install pytesseract pillow
import pytesseract
from PIL import Image

img = Image.open("receipt.png")
print(pytesseract.image_to_string(img, lang="eng"))                   # whole page, layout found automatically
print(pytesseract.image_to_string(img, config="--psm 7"))             # treat the image as one text line
data = pytesseract.image_to_data(img, output_type=pytesseract.Output.DICT)
for word, conf, x, y in zip(data["text"], data["conf"], data["left"], data["top"]):
    if word.strip():
        print(f"{word:15s} confidence {conf}  at ({x}, {y})")
'''

L_EASY = r'''
# EasyOCR: CRAFT finds the text, a CRNN with CTC reads it. pip install easyocr
import easyocr

reader = easyocr.Reader(["en", "hi"])        # load the models once, here English and Hindi
for box, text, conf in reader.readtext("shop_sign.jpg"):
    print(text, round(conf, 2), box)          # box is four corner points
'''

L_PADDLE = r'''
# PaddleOCR 3.x (pip install paddlepaddle and "paddleocr[all]", see paddleocr.ai quick start), checked December 2026
from paddleocr import PaddleOCR

ocr = PaddleOCR(
    use_doc_orientation_classify=False,
    use_doc_unwarping=False,
    use_textline_orientation=False,
    engine="paddle",
)
result = ocr.predict("./general_ocr_002.png")
for res in result:
    res.print()                        # rec_texts, rec_scores and dt_polys (the text boxes)
    res.save_to_img("output")
    res.save_to_json("output")
'''

L_TROCR = r'''
# TrOCR: a transformer that reads one cropped text line, here a handwriting model. pip install transformers torch pillow requests
import requests
from PIL import Image
from transformers import TrOCRProcessor, VisionEncoderDecoderModel

processor = TrOCRProcessor.from_pretrained("microsoft/trocr-base-handwritten")
model = VisionEncoderDecoderModel.from_pretrained("microsoft/trocr-base-handwritten", device_map="auto")

url = "https://fki.tic.heia-fr.ch/static/img/a01-122-02.jpg"          # one line from the IAM handwriting dataset
image = Image.open(requests.get(url, stream=True).raw).convert("RGB")
pixel_values = processor(image, return_tensors="pt").to(model.device).pixel_values
generated_ids = model.generate(pixel_values)
print(processor.batch_decode(generated_ids, skip_special_tokens=True)[0])
'''

L_CODES = r'''
# QR codes and shop barcodes with OpenCV. pip install opencv-python (barcode reading is built in from OpenCV 4.8)
import cv2 as cv

img = cv.imread("parcel.jpg")

qr = cv.QRCodeDetector()
text, points, _ = qr.detectAndDecode(img)
print("QR:", text if text else "none found")

bar = cv.barcode.BarcodeDetector()
ok, infos, types, corners = bar.detectAndDecodeWithType(img)
if ok:
    for info, kind in zip(infos, types):
        print(kind, info)                     # for example EAN_13 6291041500213
'''

K.lesson('pipeline', 'How a computer reads text', f'''
<p><b>Optical character recognition</b> (OCR) turns a picture of text into text you can search, copy and check. Your phone does it when you point the camera at a menu and copy the words, when a banking app reads a cheque, and when a toll camera reads a number plate. It sounds like one job, but in practice it is a chain of smaller ones.</p>
{steps('The OCR pipeline', [
    '<b>Clean up</b>: straighten a tilted page (deskew), fix lighting, sometimes turn the image into black and white (binarise).',
    '<b>Detect</b>: find where the text is, as boxes or polygons around words or lines.',
    '<b>Recognise</b>: read the letters inside each box, one line or word at a time.',
    '<b>Put it back together</b>: order the lines for reading, group them into blocks and tables.',
    '<b>Check</b>: fix obvious mistakes with a dictionary, a number format or a check digit.'])}
{table(['Where you meet OCR', 'What makes it hard'], [
    ['Number plates at toll booths and car parks', 'Speed, night, rain, dirty or bent plates, many fonts'],
    ['Cheques at banks', 'Handwritten amounts, signatures across the text, stamps'],
    ['Passports and ID cards at airports', 'Glare on plastic, small print, privacy rules'],
    ['Shop signs and menus with a phone', 'Curved text, odd fonts, many languages and scripts'],
    ['Old books and newspapers being scanned', 'Faded ink, old letter shapes, two columns'],
    ['Receipts and invoices in accounts software', 'Crumpled paper, thermal print that fades, tables']])}
{scene('80 million number plates a day', '<p>Britain runs one of the largest number plate reading systems in the world. In a letter to the Secretary of State for Transport dated 5 October 2023, the Biometrics and Surveillance Camera Commissioner, Professor Fraser Sampson, wrote that the cameras covered about 15,400 traffic lanes and made roughly 75 to 80 million reads a day. He then did a simple sum that every OCR engineer should remember. Even at 97% accuracy, that many reads could mean up to 2.4 million wrong reads every day, and a wrong read can mean a fine sent to the wrong driver. He also warned that the whole system hangs on one easy to fake thing, the plate itself, which can be cloned or covered with tape. A small error rate on a huge number of images is still a huge number of mistakes, so real systems add a second check, such as a person or a match against the car\'s make and colour, before anything happens to anyone.</p>')}
<h3>How to score OCR</h3>
<p>Accuracy as a single number hides too much. OCR is scored with the <b>character error rate</b> (CER): the fewest single letter changes needed to turn the OCR output into the true text, divided by the length of the true text. The changes are substitutions (0 read as O), deletions (a letter missed) and insertions (an extra letter). This count is the <b>edit distance</b>, also called the Levenshtein distance. The <b>word error rate</b> (WER) does the same with whole words.</p>
{fx('Character error rate', 'CER = ' + frac('<i>S</i> + <i>D</i> + <i>I</i>', '<i>N</i>'), '<i>S</i> substitutions, <i>D</i> deletions, <i>I</i> insertions, <i>N</i> letters in the true text. Lower is better, and it can go above 100% if the OCR adds lots of junk.', key=True)}
{viz('cerdist')}
{code('cer')}
{note('One wrong digit in an amount is worse than ten wrong letters in a novel. Choose your metric for your use: CER for books, exact field match for amounts, plates and ID numbers.', 'warn')}
''', kw=['OCR', 'optical character recognition', 'pipeline', 'deskew', 'binarisation', 'text detection', 'text recognition', 'ANPR', 'number plate', 'character error rate', 'CER', 'word error rate', 'edit distance', 'Levenshtein'])

K.lesson('textdet', 'Finding the text: EAST, CRAFT and DBNet', f'''
<p>Before reading, the computer must find where the words are. Text is a strange object for a detector. Lines can be very long and thin, tilted, curved around a bottle, or packed close together on a page. Ordinary object boxes, like the ones from the detection chapters, often fit badly. So text detectors have their own designs.</p>
{table(['Detector', 'Year', 'Main idea', 'Good at'], [
    ['EAST', '2017 (CVPR)', 'One network predicts, for every pixel, whether it is text and the rotated box around it', 'Fast, tilted straight lines'],
    ['CRAFT', '2019 (CVPR)', 'Predicts a heat map for each character and another for the gaps between characters, then links them', 'Curved and oddly spaced text, used by EasyOCR'],
    ['DBNet', '2020 (AAAI)', 'Predicts a text probability map and learns its own threshold map, so turning it into black and white is part of training', 'Fast and accurate, any shape, used in PaddleOCR']])}
<h3>Segmentation thinking</h3>
<p>All three treat text detection a bit like segmentation: the network paints a map that says how likely each pixel is to be text, and the boxes are found from that map afterwards. That is why they cope with curved lines. A curved word is just a curved painted region, and a polygon can follow it.</p>
<p>DBNet adds one neat trick. Older methods used a fixed threshold, such as 0.5, to turn the probability map into black and white. DBNet also predicts a <b>threshold map</b>, so each pixel gets its own threshold, and it replaces the hard step with a steep smooth curve so the whole thing can be trained. Near the edges between two close words, the learned threshold is higher, which keeps neighbouring words apart.</p>
{fx('Differentiable binarisation (DBNet)', '<i>B̂</i> = ' + frac('1', '1 + e<sup>−<i>k</i>(<i>P</i> − <i>T</i>)</sup>'), '<i>P</i> is the text probability map, <i>T</i> the learned threshold map and <i>k</i> a large number (50 in the paper) that makes the curve almost a step.', key=True)}
{steps('From probability map to text boxes', [
    'The network outputs P, for example 0.92 on letters and 0.05 on the paper around them.',
    'Threshold it to get white blobs, one per word or line.',
    'Each blob is a little thinner than the real text (the training target is shrunk on purpose so neighbours do not touch).',
    'Find the outline of each blob and grow it back out by a fixed ratio to cover the full word.',
    'Send each region, straightened into a rectangle, to the recogniser.'])}
{deep('classic tricks still work on clean pages', '<p>For a clean scan of printed text, you do not always need a neural detector. Otsu thresholding turns the page into black and white, a wide blur or morphological closing joins letters into lines, and connected components give one box per line. Tesseract has its own layout analysis that does this kind of work for printed pages. Neural detectors win on photos of the real world: signs, packaging, plates and screens.</p>')}
''', kw=['text detection', 'EAST', 'CRAFT', 'DBNet', 'differentiable binarisation', 'probability map', 'threshold map', 'rotated box', 'polygon', 'curved text', 'layout analysis'])

K.lesson('crnnctc', 'Reading a line: CRNN and CTC', f'''
<p>Once a line of text is cut out and straightened, we need to read it. The hard part is that we know the answer, for example "hello", but nobody marked where each letter starts and ends. Letters are different widths, and spacing varies. Labelling every letter position by hand for millions of lines would be impossible.</p>
<h3>CRNN: look, then read along</h3>
<p>The <b>CRNN</b> (Convolutional Recurrent Neural Network, Shi, Bai and Yao, 2015) solved this in a way still used today, for example inside EasyOCR. A CNN turns the line image into a feature map that is only one cell tall but many cells wide. Each column is one thin slice of the line, called a <b>frame</b>. A bidirectional LSTM then reads the frames from left to right and right to left, so each frame knows its neighbours. Finally, each frame predicts a probability for every character, plus one extra symbol, the <b>blank</b>.</p>
{fx('Frames from a line image', '<i>T</i> = ' + frac('<i>W</i>', 'stride'), 'A 100 pixel wide line with a total horizontal stride of 4 gives 25 frames. You need at least as many frames as letters, plus one blank between any doubled letters.', key=True)}
<h3>CTC in simple words</h3>
<p><b>Connectionist Temporal Classification</b> (CTC, Graves and colleagues, 2006) is the rule that connects many frames to a few letters. It works like reading a word that someone wrote slowly, letter by letter, and sometimes paused. To turn frames into text: first merge repeated symbols that sit next to each other, then delete the blanks. So "hh-e-ll-ll-oo" becomes "hello". The blank between the two "ll" groups is what keeps both l letters. Without it, the doubled l in "hello" could never be written.</p>
{viz('ctcgreedy')}
{code('ctcgreedy')}
<h3>The CTC loss</h3>
<p>For training, we do not know which frame string is right. Many are possible: "-hel-lo", "hhel-lo-", "he-l-lo" and so on all spell "hello". CTC simply adds them all up. For each possible frame string that collapses to the true word, it multiplies the frame probabilities along it, and adds those products. That sum is the probability of the word. The loss is minus its logarithm. The network is free to place each letter in whatever frames it finds easiest, and training gradually makes one clear alignment win.</p>
{fx('CTC loss', '<i>L</i> = −log Σ<sub>π → <i>y</i></sub> Π<sub><i>t</i>=1</sub><sup><i>T</i></sup> <i>p</i><sub><i>t</i></sub>(π<sub><i>t</i></sub>)', 'π runs over every frame string that collapses to the label <i>y</i>. The forward algorithm computes this sum with a small table in time proportional to <i>T</i> × length of <i>y</i>, instead of listing paths.', key=True)}
{viz('ctcpaths')}
{code('ctcsum')}
{note('Greedy decoding (best symbol per frame, then collapse) is fast and usually good. Beam search keeps several candidates and can add a dictionary or a language model, which helps with names, addresses and words in other languages.', 'tip')}
''', kw=['CRNN', 'CNN', 'LSTM', 'bidirectional', 'frame', 'CTC', 'connectionist temporal classification', 'blank symbol', 'collapse', 'greedy decoding', 'beam search', 'CTC loss', 'forward algorithm', 'alignment'])

K.lesson('engines', 'OCR tools you can use: Tesseract, EasyOCR, PaddleOCR and TrOCR', f'''
<p>You rarely need to train OCR from scratch. Four open source tools cover most needs, and each has a clear sweet spot.</p>
{table(['Tool', 'What it is', 'Best for', 'Version (December 2026)'], [
    ['Tesseract', 'The classic engine. Started at HP in 1985, open sourced in 2005, an LSTM recogniser since version 4 (2018)', 'Clean printed pages and scans, more than 100 languages, runs on any CPU', '5.5.4 (28 October 2026)'],
    ['EasyOCR', 'A Python library: CRAFT detector plus a CRNN recogniser with CTC', 'Photos of signs and labels, quick start in 80+ languages', '1.7.2 (September 2024)'],
    ['PaddleOCR', 'A full toolkit from Baidu with detection, recognition, orientation fixing and document parsing', 'Production use, many languages, receipts, tables and whole documents', '3.8.0 (3 December 2026)'],
    ['TrOCR', 'A transformer from Microsoft (2021): an image transformer reads a text line and a text transformer writes the letters', 'Handwriting and single lines where accuracy matters more than speed', 'In Hugging Face Transformers']])}
<p>TrOCR is different from CRNN in one important way. It has no CTC. Its decoder writes the text one token at a time, like a language model, while looking at the image. That makes it good at messy handwriting, because it can use what words usually look like. It reads one cropped line at a time, so you still need a detector before it.</p>
{setup('OCR tools on your computer', [
    ('Tesseract engine', 'Ubuntu or Debian: <code>sudo apt install tesseract-ocr</code>, and extra languages such as <code>tesseract-ocr-hin</code>. macOS: <code>brew install tesseract</code>. Windows: use the installer linked from the Tesseract documentation.'),
    ('Check it', '<code>tesseract --version</code> prints the version. <code>tesseract --list-langs</code> shows the installed languages.'),
    ('Python wrapper', '<code>pip install pytesseract pillow</code>. It calls the tesseract program, so the engine must be installed first.'),
    ('EasyOCR', '<code>pip install easyocr</code>. The first run downloads the models.'),
    ('PaddleOCR', 'Install PaddlePaddle for your machine (CPU or GPU wheel from the PaddleOCR quick start), then <code>pip install "paddleocr[all]"</code>.'),
    ('TrOCR', '<code>pip install transformers torch pillow requests</code>. A GPU helps but is not needed for a few lines.')])}
{local('Tesseract on a page, a line and word boxes', L_TESS, 'python', 'The page segmentation mode (--psm) tells Tesseract what to expect. 3 is a full page (the default), 6 one block of text, 7 one line, 8 one word. The wrong mode is the most common reason for bad results.')}
{local('EasyOCR on a photo', L_EASY, 'python', 'Each result has the four corner points of the text, the text and a confidence. Pass detail=0 to readtext to get only the strings.')}
{local('PaddleOCR 3.x pipeline', L_PADDLE, 'python', 'This is the general OCR example from the PaddleOCR quick start. The three switches turn off page orientation, page unwarping and line orientation fixes, which you can turn on for photos of documents.')}
{local('TrOCR on handwriting', L_TROCR, 'python', 'The processor resizes and normalises the image and later turns token numbers back into text. generate writes the text one token at a time.')}
{lab('beat the bad photo', '<p>Photograph the same page three times: flat in good light, tilted, and in dim light. Run Tesseract and EasyOCR on each and compute the CER against the real text with the program above. Then fix the worst photo: convert to grey, threshold with Otsu, and deskew. See which tool gains more from the clean up.</p>')}
''', kw=['Tesseract', 'pytesseract', 'page segmentation mode', 'psm', 'EasyOCR', 'PaddleOCR', 'PP-OCR', 'TrOCR', 'handwriting recognition', 'transformer OCR', 'install tesseract'])

K.lesson('codes', 'Barcodes and QR codes', f'''
<p>Some text is made for machines from the start. A shop barcode and a QR code are both designed to be read quickly and correctly, even when they are scratched, curved or photographed at an angle. Reading them is a small and very satisfying computer vision problem.</p>
<h3>Shop barcodes and check digits</h3>
<p>The barcode on a packet of biscuits is usually an <b>EAN-13</b>: 13 digits drawn as black and white bars of different widths. The last digit is a <b>check digit</b> computed from the first 12, so a scanner can tell when it has misread one of them. GS1, the body that runs these numbers, gives the rule: multiply the digits alternately by 1 and 3 from the left, add them up, and the check digit is what you need to reach the next multiple of 10.</p>
{fx('EAN-13 check digit', '<i>c</i> = (10 − (Σ<sub><i>i</i>=1</sub><sup>12</sup> <i>w</i><sub><i>i</i></sub> <i>d</i><sub><i>i</i></sub> mod 10)) mod 10', '<i>w</i><sub><i>i</i></sub> is 1 for positions 1, 3, 5 ... and 3 for positions 2, 4, 6 ... GS1\'s own example 629104150021 sums to 57, so the check digit is 3.', key=True)}
<h3>QR codes</h3>
<p>The QR code was developed by Denso Wave in Japan in 1994 to track car parts. It is a square grid of black and white modules. The three big squares in the corners are <b>finder patterns</b>. Across each one, the black and white widths go 1:1:3:1:1, a ratio a phone can spot from any angle, which tells it where the code is and which way up it is. The rest holds the data plus extra <b>Reed Solomon</b> check data that can rebuild missing parts. When a code is made you choose how much: level L restores about 7% damage, M about 15%, Q about 25% and H about 30%. More protection means a bigger grid for the same message. That is why codes with a logo printed in the middle use level H.</p>
{viz('qrlevel')}
{setup('reading codes', [
    ('Install', '<code>pip install opencv-python</code>. The QR detector is in the main package and the barcode detector is included from OpenCV 4.8.'),
    ('Light', 'Avoid glare. A shiny packet with a reflection across the bars is the most common reason for a failed read.'),
    ('Quiet zone', 'Keep the white border around a code. Cropping right to the edge can stop the finder from working.')])}
{local('QR and barcodes with OpenCV', L_CODES, 'python', 'detectAndDecode returns the text, the four corner points and a straightened copy of the code. The barcode detector currently reads EAN-8, EAN-13, UPC-A and UPC-E.')}
{note('A QR code can hold a link to anywhere. Fake QR stickers on parking meters and payment boards are a known scam. Show the user the decoded link and the domain before opening it.', 'warn')}
''', kw=['barcode', 'EAN-13', 'GS1', 'check digit', 'QR code', 'Denso Wave', 'finder pattern', 'Reed Solomon', 'error correction level', 'quiet zone', 'QRCodeDetector', 'BarcodeDetector'])

K.lesson('docai', 'Document AI: cheques, forms and ID cards', f'''
<p>Reading every word on a page is only half the job. A bank wants the amount, the date and the account number, not a pile of words. <b>Document AI</b> turns a page into named fields and tables. It combines OCR with layout: where each word sits on the page, how big it is, and what is next to it.</p>
{table(['Approach', 'How it works', 'Examples'], [
    ['Templates and rules', 'Fixed boxes for a known form, plus patterns for dates and amounts', 'Old invoice scanners, one bank\'s own cheque layout'],
    ['OCR plus layout models', 'Run OCR, then a model that sees each word, its box and the image, and labels it (amount, date, name)', 'LayoutLM family (2020 onwards), PaddleOCR document parsing'],
    ['OCR free models', 'A transformer reads the page image and writes the answer directly, often as JSON', 'Donut (2022), vision language models such as PaddleOCR-VL']])}
<h3>Cheques</h3>
<p>The line of odd looking numbers at the bottom of a cheque is printed in a special font called <b>MICR E-13B</b> with magnetic ink, so machines could read it reliably long before neural networks. In India, the Reserve Bank\'s <b>Cheque Truncation System</b>, piloted in the Delhi region from 2008, means the paper cheque no longer travels: the bank sends an image of it with the MICR data. From 4 October 2025 the Reserve Bank started continuous clearing, so a cheque presented in the day can be cleared within hours. That only works because the images and the data from them are read automatically. The amount in words and the amount in figures are both read and compared, a built in check, just like a check digit.</p>
<h3>Passports and ID cards</h3>
<p>The two lines of letters and chevrons (&lt;&lt;&lt;) at the bottom of a passport are the <b>machine readable zone</b> (MRZ), defined by ICAO document 9303. A passport has two lines of 44 characters. Key fields, such as the passport number and date of birth, are followed by a check digit. Digits keep their value, letters A to Z count as 10 to 35 and the filler &lt; counts as 0. Multiply by the weights 7, 3, 1, 7, 3, 1 ... and take the sum modulo 10. A one letter OCR slip almost always breaks the check, so the app knows to try again.</p>
{fx('MRZ check digit', '<i>c</i> = (Σ<sub><i>i</i></sub> <i>v</i>(<i>ch</i><sub><i>i</i></sub>) × (7, 3, 1)<sub><i>i</i> mod 3</sub>) mod 10', 'For the birth date 520727: 5×7 + 2×3 + 0×1 + 7×7 + 2×3 + 7×1 = 103, so the check digit is 3.', key=True)}
{code('checkdigit')}
<h3>Scanning IDs without keeping them</h3>
<p>An ID card holds everything a fraudster needs. A respectful design reads only the fields it needs, on the device where possible, and throws the image away. For example, a hotel check in app may need the name and the document number, and has no reason to keep a photo of the whole card. Mask numbers on screen (show only the last four digits), never log the raw image, and delete the result once the job is done. Many countries, including India with its Digital Personal Data Protection Act of 2023, now put this kind of data minimisation into law.</p>
{table(['Field', 'Check you can add'], [
    ['Amount on a cheque', 'Amount in words must match amount in figures'],
    ['Barcode number', 'EAN-13 check digit'],
    ['Passport number and dates', 'MRZ check digits, and a date that is a real date'],
    ['Number plate', 'Pattern for the country, and a second camera or a person before any fine'],
    ['Invoice total', 'Line items must add up to the total']])}
{ladder(
    '<p>OCR finds the words in a picture, then reads them letter by letter. Codes like barcodes and QR codes are made for machines and carry extra numbers that catch mistakes.</p>',
    '<p>The pipeline is clean up, detect (EAST, CRAFT, DBNet), recognise (CRNN with CTC, or TrOCR), then post process. CTC merges repeats and drops blanks. CER is edit distance divided by the true length. Tesseract suits clean scans, EasyOCR and PaddleOCR suit photos.</p>',
    '<p>The CTC loss is −log of the sum over all alignments, computed by the forward algorithm in O(T × |y|). DBNet learns a per pixel threshold with a steep sigmoid so binarisation is trainable. Document AI joins text, boxes and image features (LayoutLM), or skips OCR with an encoder decoder (Donut). Check digits (GS1 mod 10, ICAO 7 3 1) and cross field rules turn OCR into reliable data.</p>',
    '<p>Open problems include low resource scripts and mixed language pages, historical documents, handwriting in the wild, long documents with charts and tables, and vision language models that read pages end to end but can invent text that is not there. Privacy preserving pipelines that never store the raw image are an active engineering area.</p>')}
''', kw=['document AI', 'layout', 'LayoutLM', 'Donut', 'key value extraction', 'cheque', 'MICR', 'E-13B', 'Cheque Truncation System', 'MRZ', 'ICAO 9303', 'passport', 'ID scanning', 'data minimisation', 'privacy'])

# ---------------------------------------------------------------- quiz
K.quiz('e', 'What does OCR stand for?', ['Object colour recognition', 'Optical character recognition', 'Online code reader', 'Optical contrast range'], 1,
       'It reads characters from light.', 'Optical character recognition turns a picture of text into real text.')
K.quiz('e', 'What are the two main steps inside modern OCR, after clean up?', ['Blur and sharpen', 'Detect where the text is, then recognise the letters', 'Colour and crop', 'Compress and save'], 1,
       'Where, then what.', 'A detector finds text regions, and a recogniser reads each region.')
K.quiz('e', 'Using the CTC rule, what does the frame string "cc-a-tt" become?', ['ccatt', 'cat', 'c-a-t', 'ca'], 1,
       'Merge repeats, then drop blanks.', 'cc becomes c, a stays, tt becomes t, and the blanks are removed: "cat".')
K.quiz('e', 'Which QR error correction level can rebuild the most damage?', ['L', 'M', 'Q', 'H'], 3,
       'The last letter.', 'Level H restores about 30%, Q about 25%, M about 15% and L about 7%.')
K.quiz('m', 'Why does CTC need a blank symbol?', ['To save memory', 'To separate doubled letters, such as the two l letters in "hello", and to mark frames with no letter', 'To mark the end of a page', 'It does not need one'], 1,
       'What happens to "ll" without it?', 'Repeats are merged, so without a blank between them two l letters would become one.')
K.quiz('m', 'What does a CRNN use to read a line image?', ['Only a CNN', 'A CNN for features, a bidirectional LSTM along the frames, and CTC for the output', 'A decision tree', 'A transformer decoder with no CNN'], 1,
       'Convolutional, recurrent, then a loss.', 'CNN columns become frames, the LSTM gives each frame context, and CTC turns frames into text.')
K.quiz('m', 'What is special about DBNet?', ['It uses no network', 'It learns a threshold map so turning the probability map into black and white is part of training', 'It reads handwriting only', 'It only works on barcodes'], 1,
       'Differentiable binarisation.', 'DBNet predicts a threshold per pixel and uses a steep sigmoid, so the binarisation step can be trained.')
K.quiz('m', 'The OCR reads "INV0ICE" for "INVOICE". What is the CER?', ['0%', 'About 14.3%', '50%', '100%'], 1,
       'One substitution out of 7 letters.', '1 ÷ 7 ≈ 0.143, or about 14.3%.')
K.quiz('h', 'How does TrOCR differ from a CRNN?', ['It uses CTC', 'It has a transformer decoder that writes the text token by token, with no CTC', 'It does not need images', 'It detects text in whole pages'], 1,
       'Encoder and decoder.', 'TrOCR pairs an image transformer encoder with a text transformer decoder, like a language model looking at the image.')
K.quiz('h', 'Why do the finder patterns of a QR code use the ratio 1:1:3:1:1?', ['It looks nice', 'The same ratio appears along any line through the square, so a reader can find the code at any angle', 'It stores the data', 'It is the error correction'], 1,
       'Any line through the middle.', 'Scanning across a finder in any direction gives the same black and white ratio, a pattern unlikely to appear by chance.')
K.quiz('x', 'A plate system makes 80 million reads a day at 97% accuracy. Roughly how many wrong reads is that a day?', ['24,000', '240,000', '2.4 million', '24 million'], 2,
       '3% of 80 million.', '0.03 × 80,000,000 = 2,400,000, the figure in the 2023 letter to the UK Transport Secretary.')
K.quiz('x', 'How does the forward algorithm make the CTC loss practical?', ['It ignores most paths', 'It sums over all alignments with a table whose size grows with T × label length, instead of listing paths', 'It uses greedy decoding', 'It only scores the best path'], 1,
       'Dynamic programming.', 'Paths share prefixes, so partial sums can be stored and reused, like the edit distance table.')

# ---------------------------------------------------------------- worked problems
K.calc('e', 'Collapse the frame string "--hh-ii--" with the CTC rule. How many letters are in the result?', '2', 'Merge repeats, then drop blanks.',
       ['hh becomes h, ii becomes i.', 'Drop the blanks.', eq('"hi" has 2 letters')], check=2)
K.calc('e', 'A cropped text line is 128 pixels wide and the CNN has a total horizontal stride of 4. How many frames does CTC see?', '32', 'T = W ÷ stride.',
       ['Each frame covers 4 pixels of width.', '128 ÷ 4 = 32.', eq('T = 32 frames')], check=32)
K.calc('e', 'QR level M rebuilds about 15% damage. A sticker covers 20%. By how many percentage points is it over the limit?', '5', 'Damage minus capacity.',
       ['20 − 15.', eq('5 points over'), 'Choose level H (about 30%) for codes that get a logo or sticker.'], check=5)
K.calc('m', 'What is the smallest number of frames CTC needs to write "hello"?', '6', 'One frame per letter, plus a blank between the two l letters.',
       ['"hello" has 5 letters.', 'The two l letters must be split by a blank, or they merge: h, e, l, blank, l, o.', eq('5 letters + 1 blank = 6 frames')], check=6)
K.calc('m', 'True text "PAY 2500" (8 characters). OCR reads "PAY 25O0". What is the CER in percent?', '12.5', 'One substitution.',
       ['O was read in place of 0: 1 edit.', '1 ÷ 8 = 0.125.', eq('CER = 12.5%')], check=12.5, tol=1e-9)
K.calc('m', 'True text "CAT" and OCR output "CART". What is the edit distance?', '1', 'One insertion.',
       ['Removing the R from CART gives CAT.', eq('1 edit'), 'CER = 1 ÷ 3 ≈ 33%.'], check=1)
K.calc('m', 'Use GS1\'s rule on 629104150021. The weighted sum is 57. What is the check digit?', '3', 'Next multiple of 10 minus the sum.',
       ['The next multiple of 10 at or above 57 is 60.', eq('60 − 57 = 3'), 'The full barcode is 6291041500213.'], check=3)
K.calc('h', 'Compute the MRZ check digit for the birth date 520727 with weights 7, 3, 1.', '3', 'Multiply, add, then mod 10.',
       ['5×7 = 35, 2×3 = 6, 0×1 = 0.', '7×7 = 49, 2×3 = 6, 7×1 = 7.', 'Sum = 103.', eq('103 mod 10 = 3')], check=3)
K.calc('h', 'In the MRZ, what value does the letter L have?', '21', 'A is 10.',
       ['A = 10, and each later letter adds 1.', 'L is 11 letters after A.', eq('L = 10 + 11 = 21')], check=21)
K.calc('h', 'Two frames, symbols blank, a and b. Frame 1: p(-) = 0.5, p(a) = 0.4. Frame 2: p(-) = 0.3, p(a) = 0.5. What is P("a") under CTC?', '0.57', 'Add the paths "a-", "-a" and "aa".',
       ['"a-": 0.4 × 0.3 = 0.12.', '"-a": 0.5 × 0.5 = 0.25.', '"aa": 0.4 × 0.5 = 0.20.', eq('0.12 + 0.25 + 0.20 = 0.57')], check=0.57, tol=1e-9)
K.calc('x', 'A plate camera network makes 75 million reads a day at 97% accuracy. How many wrong reads is that, in millions?', '2.25', '3% of 75 million.',
       ['0.03 × 75 = 2.25.', eq('2.25 million wrong reads a day'), 'The 2023 letter used 80 million to get its 2.4 million figure.'], check=2.25, tol=1e-9)
K.calc('x', 'A page has 1,800 characters. The OCR has a CER of 2%. About how many character errors should you expect on the page?', '36', 'CER × N.',
       ['0.02 × 1,800.', eq('36 errors'), 'That is still several mistakes per paragraph, which is why money fields need checks.'], check=36, tol=1e-9)

# ---------------------------------------------------------------- assignments
K.assign('ctc_collapse', 'e', 'Greedy CTC collapse',
         '<p>Write <code>collapse(frames)</code>. <code>frames</code> is a string of the best symbol per frame, with <code>-</code> as the blank. Merge runs of the same symbol, then remove blanks, and return the text.</p>',
         '''
def collapse(frames):
    # your code here
    pass
''', [('collapse("hh-e-ll-ll-oo-")', 'hello'), ('collapse("--cc-aaa--tt-")', 'cat'), ('collapse("----")', ''), ('collapse("a-a")', 'aa')],
         '''
def collapse(frames):
    out, prev = [], None
    for ch in frames:
        if ch != prev and ch != "-":
            out.append(ch)
        prev = ch
    return "".join(out)
''', 'Remember the previous symbol, including blanks. A letter is new if it differs from the previous frame.',
         '<p>The last test shows why the previous symbol must include the blank: in "a-a" the blank breaks the run, so both a letters are kept.</p>')
K.assign('cer_rate', 'm', 'Character error rate',
         '<p>Write <code>cer(truth, read)</code> that returns the edit distance (substitutions, insertions and deletions each cost 1) divided by <code>len(truth)</code>, rounded to 3 decimals.</p>',
         '''
def cer(truth, read):
    # your code here
    pass
''', [('cer("INVOICE", "INV0ICE")', 0.143), ('cer("CAT", "CART")', 0.333), ('cer("ABC", "ABC")', 0.0), ('cer("AB", "")', 1.0)],
         '''
def cer(truth, read):
    prev = list(range(len(read) + 1))
    for i in range(1, len(truth) + 1):
        cur = [i]
        for j in range(1, len(read) + 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (truth[i - 1] != read[j - 1])))
        prev = cur
    return round(prev[-1] / len(truth), 3)
''', 'Build the edit distance table one row at a time. Each cell is the cheapest of above + 1, left + 1, and diagonal + 0 or 1.',
         '<p>Missing everything costs one deletion per letter, so the last test gives exactly 1.0. Adding junk can push CER above 1.</p>')
K.assign('ean13', 'e', 'EAN-13 check digit',
         '<p>Write <code>ean13_check(first12)</code> that takes a string of 12 digits and returns the check digit as an int, using GS1\'s rule: weights 1, 3, 1, 3 ... from the left, then (10 − sum mod 10) mod 10.</p>',
         '''
def ean13_check(first12):
    # your code here
    pass
''', [('ean13_check("629104150021")', 3), ('ean13_check("400638133393")', 1), ('ean13_check("000000000000")', 0)],
         '''
def ean13_check(first12):
    s = sum(int(d) * (3 if i % 2 else 1) for i, d in enumerate(first12))
    return (10 - s % 10) % 10
''', 'Index 0 has weight 1, index 1 has weight 3, and so on.',
         '<p>The outer mod 10 matters: when the sum is already a multiple of 10 the check digit is 0, not 10.</p>')
K.assign('mrz_check', 'h', 'Passport MRZ check digit',
         '<p>Write <code>mrz_check(field)</code>. Digits keep their value, letters A to Z are 10 to 35, and <code>&lt;</code> is 0. Multiply by the weights 7, 3, 1 repeating, add up and return the sum mod 10.</p>',
         '''
def mrz_check(field):
    # your code here
    pass
''', [('mrz_check("520727")', 3), ('mrz_check("L")', 7), ('mrz_check("<<<")', 0), ('mrz_check("AB1")', 4)],
         '''
def mrz_check(field):
    total = 0
    for i, ch in enumerate(field):
        if ch == "<":
            v = 0
        elif ch.isdigit():
            v = int(ch)
        else:
            v = ord(ch) - ord("A") + 10
        total += v * (7, 3, 1)[i % 3]
    return total % 10
''', 'ord(ch) − ord("A") + 10 gives A = 10, B = 11 and so on.',
         '<p>"AB1" is 10×7 + 11×3 + 1×1 = 104, so the check digit is 4. Swap any one letter and the digit almost always changes, which is how scanners catch OCR slips.</p>')

K.must('OCR pipeline', 'Clean up, detect text regions, recognise each line, put the reading order back, then check. Score with CER = (S + D + I) ÷ N from edit distance.')
K.must('Text detection', 'EAST predicts rotated boxes per pixel, CRAFT predicts character and link heat maps, DBNet predicts a probability map and a learned threshold map with B = 1 ÷ (1 + e^(−k(P − T))).')
K.must('CRNN and CTC', 'A CNN makes frames, a BiLSTM reads them, CTC outputs a symbol or blank per frame. Decode by merging repeats then dropping blanks. Loss = −log of the sum over every alignment, by the forward algorithm.')
K.must('Tools', 'Tesseract 5.5.4 for clean scans (set --psm), EasyOCR (CRAFT plus CRNN) and PaddleOCR 3.x for photos and documents, TrOCR for handwriting lines.')
K.must('Codes and documents', 'EAN-13 check digit uses weights 1 and 3. QR levels L, M, Q, H rebuild about 7, 15, 25, 30%. MRZ check digits use weights 7, 3, 1. Read only the fields you need and do not keep ID images.')

T = K.topic(
    slug='ocr-documents', topic='ocr', step=(6, 'Finding objects', 'cv-detection', 'Object detection from the ground up: anchors, losses, duplicate removal, the main architectures and how detectors are scored.', 'College and masters'),
    title='Reading text, codes and documents (OCR)', short='OCR and documents', badge='6.6', minutes=55, added='2026-12-24',
    lead='Follow a picture of text through detection and recognition, decode CTC by hand, score OCR with the character error rate, use Tesseract, EasyOCR, PaddleOCR and TrOCR, read barcodes and QR codes, and pull fields from cheques and passports without keeping what you do not need.',
    desc='The OCR pipeline, number plate reading at scale, CER and WER, text detection with EAST, CRAFT and DBNet, CRNN, CTC decoding and the CTC loss, Tesseract, EasyOCR, PaddleOCR, TrOCR, EAN-13 and QR codes with error correction, document AI, cheques and MICR, passport MRZ check digits and privacy.',
    summary='OCR pipeline, text detection, CRNN with CTC, OCR tools, character error rate, barcodes and QR codes, document AI and ID scanning.',
    keywords=['OCR', 'text detection', 'text recognition', 'CRNN', 'CTC', 'Tesseract', 'EasyOCR', 'PaddleOCR', 'TrOCR', 'character error rate', 'barcode', 'QR code', 'document AI', 'MRZ', 'number plate recognition'],
    recap='<p>OCR finds text regions, reads each line and checks the result. CRNN models turn a line into frames and CTC turns frames into letters by merging repeats and dropping blanks, while TrOCR writes text with a transformer. CER measures errors with edit distance. Barcodes, QR codes and passports carry check digits and error correction that catch reading mistakes, and documents with personal data should be read for the fields you need and then forgotten.</p>')
