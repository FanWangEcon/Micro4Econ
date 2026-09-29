# Prompt clean up

## Explaining what is inside `Micro4Econ_local`

I want to build a quarto book based on a class I taught. All class notes are written in markdown files, stored as RMD, or md. some files have code snippets

Initially, I had all my notes in `Micro4Econ_local` folder (C:\Users\fan\UH-ECON Dropbox\Fan Wang\repos\Micro4Econ_local). 

Generally the structure of the folder was, for example in `producer/costmin_profitmax`:

- I have two md or rmd files, `producer/costmin_profitmax/costconcave_profitconvex.md` and `producer/costmin_profitmax/costmin_profitmax.rmd`. 
- There is also the file `producer/costmin_profitmax/dual.md`, but this was partly abondoned, did not really work much on it. 
- For the two files that I did work a lot on, you can see that there is a bunch of pdf files created in the folder with these file names, the pdf files have the dates in the file name, and in 2025 files, there is also often a suffix V0, V1, etc. indicating which version of file this was.  

I do not have an overall table of content that laid out the sequence of materials. 

However, by examining the dates in the PDF files, you can see the sequence in which the materials were introduced. Broadly, the course had four components:

1. Starting example, with basic producer theory, consumer theory, aggregation and equilibrium examples, these often had september dates
2. Then producer theory and examples
3. Then consumer theory and examples
4. Then equilibrium theory and examples

## What is already inside `Micro4Econ`

In the `Micro4Econ` folder, I already begun migrating contents over from `Micro4Econ_local`, Specifically, I have migrated content related to: (1) "Starting example, with basic producer theory, consumer theory, aggregation and equilibrium examples, these often had september dates"; and also the producer theory part of (2), although not the example part of (2) yet; I have not migrated over (3) and have not migrated over (4) contents

To help with giving clarity to the file sequencing, you can see that I created folders, and inside each sortable file names indicating their sequence in the file organization. 

THe folders are `introduction`, which corresponds to (1), and then followed by: producer_curvature, producer_ces, and producer_optimize, which should come in sequence. These three folders include contents related to the "producer theory", not examples.

## Prior file migration example

Closely review the `C:\Users\fan\Documents\UH-ECON Dropbox\Fan Wang\repos\Stam4Econ_local` to `C:\Users\fan\Documents\UH-ECON Dropbox\Fan Wang\repos\Stam4Econ` migration. Review the prompt.md files in each. 

There I did not do any manual movement of folders and subfolders, but via the prompt and to fully migrate via AI from the `Stam4Econ_local` folder to the `Stam4Econ` folder. 

You can review the successfully created quarto book and site in the `C:\Users\fan\Documents\UH-ECON Dropbox\Fan Wang\repos\Stam4Econ\_book` folder.

## What I would like to do here. 

I want to create a quarto book similar to the quarto book output in `C:\Users\fan\Documents\UH-ECON Dropbox\Fan Wang\repos\Stam4Econ\_book`. So review the prompt.md instruction in `Stam4Econ_local` and `Stam4Econ` and see how we converted all the rmd files to qmd and generated the book

Since I have already migrated over four folders or Contents from `Micro4Econ_local` to `Micro4Econ`, your job is two-fold:

Part 1, Convert to QMD the rmd already in the `Micro4Econ` folder.

Part 2, Create additional folders and put relevant files into each for contents related to (2)'s producer examples part, and (3) consumer theory and examples, and (4) equilibrium theory and examples.

To do this:

- review all relevant rmd or md files in `Micro4Econ_local`, review in particular the PDF output date. Only consider migrating over the rmd/md files, whose PDF output date is from 2025. 
- organize the files with naming convention similar to the existing files in `Micro4Econ`. In deciding on which file to by 1, 2, 3, review carefully the dates in my PDF output names from `Micro4Econ_local`, sort basically by those dates. And organized based on folder and subfolder names in `Micro4Econ_local` to create new folder names in `Micro4Econ`.

Have a clean `_quarto.yml` at the end, based on which we can output quarto appropriately. Use similar formatting and styling here as what we did in `Stam4Econ`. 

Output the files.

I already have a remote repo `https://github.com/FanWangEcon/Micro4Econ`, the Micro4Econ folder should be a git project folder, it will sync with `https://github.com/FanWangEcon/Micro4Econ`, although do not do that yet, just set it up locally so that I can push to the repository. You can pull from `Micro4Econ` first, to make sure you have all the contents that is remote locally first, before adding new local contents to the folder.

I have WSL2 on my computer. 

Do all the installation and packaging inside a new WSL2 conda environment, call that `wk_micro4econ`.

## Additional instructions interation

2026-09-29 09:35:20

Create two separate `producer_exa` folders, `producer_exa_credit` including files related to capital constraint, costly state verification as well as adverse selection. And `producer_exa_humancapital` to include `production_dynamic_human_capital.Rmd`. And `producer_exa_discret` to look at discrete choice producer problems, with `gender harassment (20251007)` included, and `entrepreneurial choice (20250930)`. So three producer example folders. 

In the equilibrium part, `equilibrium_childcare` and `equilibrium_finance` are two sets of results to be included under an `equilibrium_exa` folder. These are examples. 

In constrast, `equilibrium_endowment`, `equilibrium_production`, and `equilibrium_welfare` should be in an `equilibrium_welfare` folder, focused on "Theory" related to equilibrium.