![Pet Theory — Reviewer 2 brings you a marked-up paper](site/social.png)

# Pet Theory

**Everyone has one. Let’s test yours.**

Turn a question into a paper another person can challenge. Your agent reads sources, writes a test and draws a qualified conclusion. Pet Theory records the evidence, builds an offline reader and packages the work for the next researcher.

[Set up your agent](SETUP.md) · [Read a real paper](site/study/paper.pdf) · [Download the complete study](https://raw.githubusercontent.com/Liaust/pet-theory/main/site/study.zip) · [How the format works](docs/PACK.md)

## Give this to your agent

> Set up Pet Theory in this project from https://github.com/Liaust/pet-theory using SETUP.md. Ask me what to investigate.

Start in an empty project on Linux, macOS or WSL with Python 3.11+. The project-local installer works without pip. Chromium or Google Chrome prints the PDF. For an HTML-only handoff, export with `--no-pdf`.

From a reviewed clone, run `python3 -I install.py --host codex --project /path/to/your/project`. Open the project in Codex and ask `$pet-theory` a question. The same installer supports `--host claude` for Claude Code. The [field guide](skills/pet-theory/references/field-guide.md) also works directly from the checkout.

Your agent supplies research tools, model access and judgment. The local recorder needs no hosted service. It never schedules a background investigation. Review generated code before running it.

## Prove us wrong

**Does it rain more on weekends in Groningen?** We compared 1,564 full local weeks of [KNMI weather observations](https://www.knmi.nl/nederland-nu/klimatologie/uurgegevens) at Groningen Airport Eelde from 1991 to 2020. A fresh agent received the exported folder, reproduced the output byte for byte and tried a different definition of rainier.

| Daily measure | Weekends | Weekdays | Weekend difference | Approx. 95% year-block interval |
|---|---:|---:|---:|---:|
| [Precipitation depth](site/study/) | 2.228 mm | 2.191 mm | +0.037 mm | −0.083 to +0.155 mm |
| [Precipitation duration](site/challenge/) | 113.444 min | 112.734 min | +0.710 min | −4.711 to +6.407 min |

Both intervals span zero. One airport gauge measures all forms of precipitation. That leaves plenty of room to disagree about a particular neighbourhood or the timing of a bike ride.

[Original PDF](site/study/paper.pdf) · [Original ZIP](https://raw.githubusercontent.com/Liaust/pet-theory/main/site/study.zip) · [Follow-up PDF](site/challenge/paper.pdf) · [Follow-up ZIP](https://raw.githubusercontent.com/Liaust/pet-theory/main/site/challenge.zip)

Unzip either study and open `index.html`. Or, after inspecting the code, try the example from the repository root.

```sh
python3 -m pet_theory verify site/study
(cd site/study/files && python3 analyze.py)
python3 -m pet_theory fork site/study ../daylight "Does the pattern hold in daylight hours?"
python3 -m pet_theory resume ../daylight
```

The example is independent of the installation. New investigations begin with no papers or data. Keep your unpublished workspace outside this repository.

## Build and inspect

```sh
python3 -m unittest discover -s tests
python3 -m http.server 8000 --bind 127.0.0.1 --directory site
```

Open [the local website](http://127.0.0.1:8000/). The original dog, Reviewer 2, fetches the paper you hoped didn't exist. Click him.

[Vision](VISION.md) · [Product](PRODUCT.md) · [Architecture](ARCHITECTURE.md) · [Brand](BRAND.md) · [Verification](docs/VERIFICATION.md) · [Roadmap](ROADMAP.md)

Apache-2.0 covers the software and original materials. [Anton](site/fonts/anton-OFL.txt) and [Inter](site/fonts/inter-OFL.txt) carry their own licenses. The example credits [KNMI](site/study/files/README.md) for the source observations. Research packs have independent terms.
