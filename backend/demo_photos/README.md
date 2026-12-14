# Demo listing photos

Photos in this folder replace the generated title cards on the 18 demo listings, and
they **stay** on Render's free plan. Uploaded files disappear there whenever the server
restarts, but this folder is part of the code, so every deploy copies the photos back.

## How to add a photo

1. Name the photo after the listing, using the file name from the table below.
   For more photos of the same listing, add `-2`, `-3`, … (up to 5 per listing):
   `casio-calculator.jpg`, `casio-calculator-2.jpg`.
2. Put it in this folder (`backend/demo_photos/`). JPG, PNG and WEBP work; iPhone HEIC
   photos must be saved as JPG first.
3. On your computer, see it straight away:
   ```
   python manage.py demo_photos
   ```
4. For the live site, commit and push to `main`. Render rebuilds and uses the photos.

A listing that has photos here always shows exactly these photos: they replace the
generated cards and any photo uploaded for it through the website. Listings without
photos here keep their cards.

The build turns photos upright, shrinks them to at most 1600 px and removes their
hidden details (phone photos can contain the place they were taken). Keep each file
under about 5 MB so the repository stays small, and only use your own photos or
free-licence ones (for example from Pexels or Unsplash).

## File names

| Listing | File name | Seller |
|---|---|---|
| Engineering Mathematics – B.S. Grewal (44th Ed.) | `grewal-maths-book.jpg` | Aarav Sharma |
| Casio fx-991ES Plus Scientific Calculator | `casio-calculator.jpg` | Priya Nair |
| Dell Inspiron 15 Laptop – i5 11th Gen, 8GB RAM | `dell-laptop.jpg` | Rohan Kulkarni |
| Wildcraft College Backpack – 35L | `wildcraft-backpack.jpg` | Sneha Reddy |
| White Lab Coat – Full Sleeves (Size M) | `lab-coat.jpg` | Karthik Iyer |
| Engineering Drawing Instrument Box + Mini Drafter | `drawing-instruments.jpg` | Ananya Gupta |
| Sony WH-CH720N Noise Cancelling Headphones | `sony-headphones.jpg` | Priya Nair |
| Data Structures Using C – Reema Thareja | `data-structures-book.jpg` | Aarav Sharma |
| Hercules Roadeo Hybrid Bicycle | `hercules-bicycle.jpg` | Rohan Kulkarni |
| SG English Willow Cricket Bat | `cricket-bat.jpg` | Karthik Iyer |
| Philips LED Study Table Lamp | `study-lamp.jpg` | Sneha Reddy |
| Prestige Electric Kettle 1.5L | `electric-kettle.jpg` | Ananya Gupta |
| College Fest Hoodie – Navy Blue (Size L) | `fest-hoodie.jpg` | Priya Nair |
| Classmate Notebooks – Pack of 6 (Unused) | `classmate-notebooks.jpg` | Sneha Reddy |
| Redmi Note 12 Pro – 8GB/128GB | `redmi-phone.jpg` | Karthik Iyer |
| Fastrack Analog Watch – Unisex | `fastrack-watch.jpg` | Ananya Gupta |
| Yonex Badminton Racket + Shuttle Box | `badminton-racket.jpg` | Aarav Sharma |
| Operating System Concepts – Galvin (9th Ed.) | `os-concepts-book.jpg` | Rohan Kulkarni |

