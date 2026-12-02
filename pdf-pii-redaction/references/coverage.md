# What the redaction finds, and what it does not

Every page is searched twice: in the PDF's own text layer (with the position of each character) and in what Tesseract reads from the rendered page (with the position of each word). Whatever either finds is burnt. Then every value found anywhere in the file is searched for on every page, so a name found after a label is also removed where it stands alone. Nothing in this table has a measured recall: each row is **not validated** on real documents.

## Identifiers

| Identifier | How it is found | Status |
|---|---|---|
| Dates, with a day and a month, in any order and many languages and scripts (`03/14/1952`, `3/14/52`, `2021-03-14`, `14 March 2021`, `March 14, 2021`, `14 de marzo de 2021`, era and Buddhist years) | phi-deidentification's `find_dates` and date patterns, copied unchanged | not validated |
| A day and a month after a date word (`admitted 14/3`, `seen 03-14`) | the same patterns | not validated |
| Birth years 90 or more years ago (`born 1931`, `YOB 1930`) | the same patterns | not validated |
| Ages over 89 (`92 years old`, `Age: 93`, `a 95F`, `in her late 90s`, `nonagenarian`) | the same patterns | not validated |
| Medical record, account, member, policy, licence, device and other numbers after a label (`MRN: 00123456`, `Account 12345`) | the same patterns | not validated |
| Numbers of seven or eight digits standing alone, and of nine or more | this skill's rule and the same patterns | not validated |
| Social Security numbers (`123-45-6789`, `SSN 123 45 6789`) | the same patterns | not validated |
| US telephone and fax numbers, with or without `+1` (`(415) 555-0134`, `415.555.0134`, `Tel 555 0134`), and international numbers with `+` | the same patterns | not validated |
| ZIP codes after a state or a label, and ZIP+4 (`CA 94143`, `ZIP: 94143`, `94143-1234`) | the same patterns | not validated |
| Street addresses, PO boxes, a city before a state, and text after `Address:` | the same patterns | not validated |
| Email addresses, web addresses, IP addresses, device and vehicle identifiers, health plan numbers (MBI), IBANs (checked), card-style numbers | the same patterns | not validated |
| Names after a person label (`Patient:`, `Name:`, `Contact:`, `Mother:`), a title (`Dr.`, `Ms.`), a salutation (`Dear`) or a signature or routing label (`Signed:`, `Attending:`, `cc:`) | the same patterns, and this skill's rules for letters | not validated |
| Names and numbers the person lists in a terms file | an exact, case-blind, whole-word match | not validated |

The patterns run on each line alone, so a label at the end of one line never takes the first word of the next one and hides it from the patterns after it, and once more on the whole page, so a value written on the line after its label is still found.

## Not found

- **Names with no label, title or salutation** ("Jane joined the group"). Only the person's terms file finds them. No named-entity model ships with this skill: the small English model the source project used was not evaluated on clinical or research PDFs, and no larger model was evaluated either.
- **Handwriting, signatures, initials, faces and photographs.** A page that holds an image is flagged `images_not_checked`.
- **Text drawn as vector outlines or shapes** and text the OCR cannot read (low contrast, unusual fonts, rotated or vertical text, scripts other than Latin): OCR reads English only. Such text is not searched, but its page is flagged (see below).
- **Bare five-digit numbers** with no state or label, which the script cannot tell from other numbers.
- **Content of attachments.** A file with an attachment or a file-attachment annotation is refused, not processed.
- **Dynamic (XFA) form content** that does not render; such a file is flagged `xfa_form_may_not_render`.

## Pages flagged for review

A flag names the pages a person must look at with particular care. It does not remove anything, and a page with no flag still needs the person's check.

- `marks_not_read`: the rendered page shows marks that lie outside every visible character of the text layer and every word the OCR read with confidence (60 or more), so nothing searched them for identifiers, and the leak check, which reads with the same OCR, cannot see them either. Text drawn as shapes, text the OCR could not make out, a signature, a stamp, a logo, a drawing, an annotation's icon and a form's tick boxes all raise it. A mark here is ink darker than mid-grey (a grey level under 160 of 255) whose own extent is at least 4 points tall and 4 points wide. Left out, so they raise nothing: straight dark runs of half an inch or more along a pixel row (rules, borders, filled bars and boxes), lines and dots less than 4 points across, light ink (light grey, and light colours such as yellow), light marks on a dark ground, and ink on or right beside text that was read (the check works on a grid of 2-point squares, and a square that holds read text, or touches one that does, counts as read). A mark that a read word partly covers still counts for its uncovered part. Invisible characters of the text layer (such as the hidden layer an OCR program lays over a page) do not count as reading what lies under them, since what they say need not be what the page shows.
- `ocr_low_confidence`: at least one word, and at least a tenth of the words, the OCR read on the page have a confidence under 60.
- `text_outside_latin_script`: a fifth or more of the page's letters are outside the Latin script.
- `images_not_checked`: the page holds an image object.
- `xfa_form_may_not_render`: the file is a dynamic (XFA) form.

These checks are not validated either. They are set to flag too much rather than too little: a page with a logo or tick boxes is flagged even when nothing personal is on it.

## Removed whether or not anything was found

The output is built from the rendered pages alone, so it never carries the original's text layer (including white, invisible and off-page text), annotations and their pop-up text, form fields, links and their addresses, bookmarks, the structure tree, thumbnails, XFA data, JavaScript, page-piece data, embedded image metadata, or the document's information dictionary and XMP metadata. The run counts what it dropped (`removed` in each file's record).

## Over-redaction

The rules prefer removing too much. Expect boxes over a heading after a person word (`Patient Education Materials`), over the word after a label at the end of a line, over the words around an age (`92 years old`), over every place a found name's words appear (a surname that is also an ordinary word), and over long numbers in tables. The person checks that nothing needed was removed, and especially that numbers in tables are intact before relying on the copy.

## Related documentation

- [runtime.md](runtime.md)
- [verification.md](verification.md)
