# Personal DNA Intelligence

I did a DNA test with a well-known company, looked at the ancestry map, and then found out you can download the raw data. It's a file with hundreds of thousands of lines like this:

```
rs4988235, 2, 136608646, AG
```

Not very helpful on its own. But a lot of those lines have been studied, and the research is public. So I built an app that looks them up and explains them in normal language. It runs on my own machine, because I didn't want to upload my DNA to yet another website.

![The report page](docs/images/report.png)

**Not medical advice.** See the [disclaimer](#medical-disclaimer).

*The screenshots here use sample data. I've also run the app on my own DNA, and those results are real. I'm just not putting my whole profile on GitHub.*

## The report

This is the page I'd open first. It covers health, metabolism, nutrition, sleep and physical traits, with the things worth looking at on top. For each one you get what it is, what your genes say, what that means and what you can do about it.

Red cards are the ones I'd mention to a doctor. These three are macular degeneration, psoriasis and type 2 diabetes:

![Red cards for macular degeneration, psoriasis and type 2 diabetes](docs/images/report-cards.png)

It's not all serious. It also tells you how fast you clear caffeine, whether you can probably drink milk as an adult, and if coriander is likely to taste like soap to you.

## Can you trust it?

Some of it. DNA chips misread things, especially rare variants, and plenty of studies are small or were never repeated. That's why each match has a label that says how reliable it is. If you only want the solid stuff, there's an "All trusted" tab.

![Nutrition tab with reliability labels](docs/images/nutrition.png)

## Ancestry

The app compares your DNA with public reference groups. The big regions work well. The split inside Europe is much rougher, so take it as a hint. If your file has Y markers, you can also see your father's line.

![Ancestry estimate](docs/images/ancestry.png)

## Letters your chip skipped

A chip only reads a small part of your DNA. Neighbouring letters are usually inherited together, though, so some of the missing ones can be worked out from the ones around them. The app shows how likely each guess is.

![Estimated results](docs/images/estimated.png)

## On your phone

<img src="docs/images/mobile.png" alt="The report on a phone" width="300">

It works in English and German. You can add profiles for other people and sign in with a passkey.

## What happens to your DNA

It stays on your machine. The part that reads your file has no network access at all.

The report comes from fixed rules, not from an AI, so the same file always gives you the same report. There's also a page where you can ask questions, and for that you can plug in a local AI model if you want. If you click to look something up online, the app sends the gene name and the variant number, but not your result.

## Try it

You need Linux and Python 3.11 or newer. The demo uses a tiny made-up file, so don't expect it to look as full as the screenshots.

```bash
demo=$(mktemp -d)
python3 -m dna.server --demo --vault "$demo/vault" --references "$demo/refs" --socket "$demo/run/engine.sock" &
python3 -m dna.gateway --socket "$demo/run/engine.sock"
```

Then open http://127.0.0.1:8765 and click **Load synthetic sample**.

## Install it with your coding agent

Setting this up with your own file takes some work, because you also need the public databases. The easiest way is to let a coding agent (Claude Code, Codex, Cursor and so on) do it for you.

You need a Linux computer with an encrypted disk (LUKS), Docker, about 20 GB of free space and a decent internet connection. It doesn't run directly on Windows or Mac. On my small server the databases and estimates took about 45 minutes, but plan longer if your connection is slower.

1. Download the raw data file from your DNA testing company.
2. Copy the prompt below and replace `/path/to/my-dna-file.csv` with the location of your file.
3. Send it to your coding agent on the computer where the app should run.

Many coding agents use an AI in the cloud. The prompt tells yours not to read your DNA, but only you can make sure of that, so look at each command before you approve it.

```text
Install this app and its public databases on this computer:
https://github.com/menthrix/genetics-dna-insights

Here is the file to use with the raw data: /path/to/my-dna-file.csv

PRIVACY RULES
- Never open, print, summarise, upload or copy the DNA file into this chat. Only local scripts may read it. They may show me the comment lines at the top (starting with #), column names and row counts, but no DNA results.
- Don't read or print the vault, the report or any API reply that contains my results. I'll look at them myself in the browser.
- Keep the app on 127.0.0.1. Don't expose it to the internet.
- Ask me before using sudo, installing system packages, changing disks or deleting anything.

STEPS
1. Clone the repo. Read README.md and docs/SETUP.md fully before you start.
2. Check for Linux, Python 3.11+, Docker with Compose, GnuPG, curl, free space, and a LUKS-encrypted filesystem for the vault. If something is missing, stop and explain my options. Don't bypass the encryption check.
3. Run the tests, then the demo from the README. Stop the demo afterwards.
4. Create infra/settings.env from infra/settings.example. Use separate folders for the vault, socket, references, public downloads and signatures. Set the vault to mode 0700. Build the Docker image, but don't start the engine yet.
5. Find the genome build and strand from the file's comment lines. If either isn't stated, ask me. Don't guess.
6. Install the public databases in the references folder, from official sources only:
   a. ClinVar VCF for the file's genome build, from ftp.ncbi.nlm.nih.gov/pub/clinvar. Check it against the published MD5, calculate its SHA-256, fill in manifest.json, set index_bytes to at least 5 GB, then use the repo's plan, fetch and build commands to create current.sqlite.
   b. GWAS Catalog: download the ZIP from the URL in infra/build_gwas.py and use that script to create gwas.sqlite.
   c. Ancestry (GRCh37 files only): write a local file containing only "chromosome position" for each marker, with no DNA letters. Use infra/build_1kg.py to extract chromosomes 1 to 22, at most 3 at a time, then merge them into ancestry.sqlite and run infra/validate_ancestry.py. This streams about 15 GB. The validation can take several minutes. Needs numpy; use a virtual environment.
   d. Father's line: get yleaf/data/hg19/isogg_positions_hg19.txt from github.com/genid/Yleaf and save it as ytree/isogg_positions_hg19.txt. Keep its GPL-3.0 licence file next to it.
   e. Gene names: create gene_names.json from NCBI's Homo_sapiens.gene_info.gz in this form: {"meta": {...}, "genes": {"SYMBOL": ["full name", "gene type"]}}. Check how dna/server.py reads it first.
7. Start the engine with infra/start.sh. Start the gateway so that it keeps running, and ask me before adding it as a service. The engine doesn't start again by itself after a reboot, so tell me how to start both.
8. Import my file with dna.local_import, using the correct build and strand. Report only whether it worked and the number of rows.
9. For GRCh37 files, run infra/build_estimates.py: "fetch" first, then "estimate". Ask me which region fits my ancestry best: EUR, AFR, AMR, EAS or SAS. This can take half an hour or more.
10. Check that the page opens at http://127.0.0.1:8765 and that the engine container has no network access. Give me the link, and tell me what is installed, what was skipped, and how to start, stop, back up and delete everything.

If a step fails, show me the error and fix the cause. Don't skip checks or invent data. Remind me that the results are not a diagnosis.
```

I tested these steps with a made-up DNA file in a clean folder on my own Ubuntu server, but not on a brand-new computer, so your agent may have to work out a step or two. If you'd rather do it by hand, use the [setup guide](docs/SETUP.md).

## Medical disclaimer

I'm not a doctor. This is a hobby project for learning about your own DNA. It is not a medical device or a medical test, and nothing it shows is a diagnosis or medical advice.

- Results can be wrong. Consumer DNA chips misread letters, some results are estimates, and research changes.
- A raised risk doesn't mean you have a disease or will get one. A normal result doesn't mean you're in the clear.
- Don't start, stop or change any medicine, treatment or diet because of this app. Talk to a doctor or genetic counsellor first, and confirm anything important with a clinical test.
- If you feel unwell, see a doctor, whatever the app says.
- You may find out things you'd rather not know, and they can also concern your relatives. Only use a DNA file that's yours, or one you have permission to use.

You use the app at your own risk. See the [license](LICENSE) for the legal part.

## Thanks

None of this would work without [ClinVar](https://www.ncbi.nlm.nih.gov/clinvar/), the [GWAS Catalog](https://www.ebi.ac.uk/gwas/), the [1000 Genomes Project](https://www.internationalgenome.org/) and the ISOGG Y-DNA tree, which I got through [Yleaf](https://github.com/genid/Yleaf). Their data isn't in this repo and has its own terms.

## License

Use it and change it for yourself and your family as much as you like. Commercial use isn't allowed, and neither is running it as a service for other people. Please don't re-upload it or pass it off as your own. If you want to share it, send people the link. The details are in the [license](LICENSE).
