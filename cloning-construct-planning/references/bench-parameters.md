# Bench parameters

These are starting values for writing a protocol. They are standard in published and vendor
methods, and several were compared against the table of a public software project (see
`licences-and-sources.md`). They are not a substitute for the instructions that come with the
enzyme mix, ligase, assembly mix or competent cells the person actually has. Write the final
protocol from those instructions, and keep this table as the check.

## Golden Gate, one reaction

| Item | Starting value |
| --- | --- |
| Reaction volume | 20 microlitres |
| Destination vector | 75 ng |
| Insert to vector | 2 to 1 by moles, for each insert |
| Buffer | 10x T4 DNA ligase buffer, 2 microlitres |
| Enzyme and ligase | An assembly mix for the chosen enzyme, 1 microlitre for up to 10 inserts and 2 microlitres for more than 10, or enzyme and ligase bought separately at the vendor's amounts |
| Water | To 20 microlitres |

For amplified inserts, add about six bases before the recognition site on the primer tail.

### Cycling by number of inserts

| Inserts | Program |
| --- | --- |
| 1 | 37 degrees C for 5 minutes, then 60 degrees C for 5 minutes |
| 1, library preparation | 37 degrees C for 1 hour, then 60 degrees C for 5 minutes |
| 2 to 10 | 30 cycles of 37 degrees C for 1 minute and 16 degrees C for 1 minute, then 60 degrees C for 5 minutes |
| 11 or more | 30 cycles of 37 degrees C for 5 minutes and 16 degrees C for 5 minutes, then 60 degrees C for 5 minutes |

Enzymes other than BsaI have their own best temperature (the Pryor study ran BsmBI-v2 at 42 degrees
C, for example). Take it from the vendor sheet.

## Molar amounts

Use this and not a remembered shortcut:

    picomoles = nanograms x 1000 / (base pairs x 650)
    nanograms = picomoles x base pairs x 650 / 1000

650 is the mean mass of a base pair in grams per mole. Worked example with invented values: 75 ng of
a 5,000 bp vector is 75 x 1000 / (5,000 x 650) = 0.023 pmol. A 1,000 bp insert at 2 to 1 is
0.046 pmol, which is 0.046 x 1,000 x 650 / 1000 = 30 ng. A constant that is 1,000 times too large
in this formula appeared in the table this one was checked against, and gives 23 pmol for the
vector. Always do the calculation and state the unit. If lengths are unknown, leave the amounts as
"calculate from lengths" rather than guessing.

## Transformation

- Use the competent cell vendor's amounts, heat shock and recovery times. A common pattern is a few
  microlitres of reaction into a 50 microlitre aliquot of cells, ice, a short heat shock at 42
  degrees C, recovery in rich medium, then plating on the selective medium. Times differ by cell
  type.
- Repetitive or unstable inserts are often grown at a lower temperature, such as 30 degrees C,
  and in a recombination-deficient strain. Say which strain and temperature the plan uses.
- Plate a no-insert (vector only) control for background and a positive control if the person has
  one. Write the expected number or ratio, or say none is known.
- Select with the marker of the vector. Check the antibiotic and its working concentration against
  the lab's own stock sheet.
- For a repeat, toxic or large construct, say why the host and temperature were chosen.

## Record

Write the final values with their source: the vendor sheet, the kit insert or the paper. If a value
is a default taken from this page, write "default from the planning skill, to be confirmed".
