"""Background literature and teaching references, no third-party artwork."""
REFERENCES = {
    "pino": (
        "Electron transfer from dimethylanilines to the phthalimide-N-oxyl radical",
        "The Journal of Organic Chemistry", "https://pubmed.ncbi.nlm.nih.gov/15960517/"),
    "mbh": (
        "A case study of the mechanism of alcohol-mediated Morita–Baylis–Hillman reactions",
        "Journal of the American Chemical Society", "https://pmc.ncbi.nlm.nih.gov/articles/PMC4379969/"),
    "hydrate": (
        "Addition of water to carbonyls, §19.5", "Chemistry LibreTexts",
        "https://chem.libretexts.org/Bookshelves/Organic_Chemistry/Organic_Chemistry_%28Morsch_et_al.%29/19%3A_Aldehydes_and_Ketones-_Nucleophilic_Addition_Reactions/19.05%3A_Nucleophilic_Addition_of_Water-_Hydration"),
    "hemi2": (
        "Cyclic structures and hemiacetals, §25.5", "Chemistry LibreTexts",
        "https://chem.libretexts.org/%40api/deki/pages/36457/pdf/25.5%253A%2BCyclic%2BStructures%2Bof%2BMonosaccharides%2B-%2BAnomers.pdf#page=2"),
    "enol": (
        "Enols, §23.2", "Chemistry LibreTexts",
        "https://chem.libretexts.org/Courses/University_of_Illinois_Springfield/UIS%3A_CHE_269_%28Morsch_and_Andrews%29/Chapters/Chapter_23%3A_Carbonyl_Alpha_Substitution_Reactions/23.2_Enols"),
    "mannich": (
        "Mannich reaction", "Chemistry LibreTexts",
        "https://chem.libretexts.org/Bookshelves/Organic_Chemistry/Supplemental_Modules_%28Organic_Chemistry%29/Reactions/Organic_Reactions/Mannich_Reaction"),
    "henry2": (
        "Spectroscopic study of a cinchona alkaloid-catalyzed Henry reaction", "ACS Omega",
        "https://doi.org/10.1021/acsomega.7b01713"),
    "darzens": (
        "Darzens condensation", "UCLA Illustrated Glossary of Organic Chemistry",
        "https://www.chem.ucla.edu/~harding/IGOC/D/darzens_condensation.html"),
    "sylide": (
        "Review of the sulfur ylide-mediated Corey–Chaykovsky reaction", "RSC Advances",
        "https://pmc.ncbi.nlm.nih.gov/articles/PMC12499417/"),
    "sn2prime": (
        "Nucleophilic conjugate substitution of a secondary allyl chloride", "ChemTube3D, University of Liverpool",
        "https://www.chemtube3d.com/sn2prime_allylchloride_sh/"),
    "cope": (
        "Cope elimination", "Chemistry LibreTexts",
        "https://chem.libretexts.org/Ancillary_Materials/Reference/Organic_Chemistry_Glossary/Cope_Elimination"),
    "halogood": (
        "Recent advances in γ-butyrolactones, §3.1.2", "Molecules",
        "https://pmc.ncbi.nlm.nih.gov/articles/PMC7967234/"),
    "nitrile": (
        "Chemistry of nitriles, §20.7", "Chemistry LibreTexts",
        "https://chem.libretexts.org/Bookshelves/Organic_Chemistry/Organic_Chemistry_%28Morsch_et_al.%29/20%253A_Carboxylic_Acids_and_Nitriles/20.07%253A_Chemistry_of_Nitriles"),
    "hydrogenshift": (
        "Examples of sigmatropic rearrangements, §29.8", "Chemistry LibreTexts",
        "https://chem.libretexts.org/Bookshelves/Organic_Chemistry/Organic_Chemistry_%28Morsch_et_al.%29/29%3A_Orbitals_and_Organic_Chemistry_-_Pericyclic_Reactions/29.08%3A_Some_Examples_of_Sigmatropic_Rearrangements"),
    "wittig2": (
        "The [2,3]-Wittig rearrangement", "Organic Reactions",
        "https://www.organicreactions.org/pubchapter/the-23-wittig-rearrangement/"),
    "beta2": (
        "Radical chemistry of t-butoxide, slide 5", "Princeton University, MacMillan Group",
        "https://macmillan.princeton.edu/wp-content/uploads/Radical-chemistry-of-t-butoxide-unlayered.pdf#page=5"),
    "dispro2": (
        "Rates of disproportionation and recombination of ethyl radicals", "Journal of the American Chemical Society",
        "https://doi.org/10.1021/ja00159a020"),
    "thiol": (
        "Radical addition to unsaturated bonds, thiol–ene chemistry", "ACS GCI Pharmaceutical Roundtable",
        "https://reagents.acsgcipr.org/reagent-guides/thioether-formation/list-of-reagents/radical-addition-to-unsaturated-bonds-thiol-ene-yne-reactions/"),
    "benzilic": (
        "Named reactions under mechanochemical conditions, §8.7", "Chemical Reviews",
        "https://doi.org/10.1021/acs.chemrev.5c00882"),
    "sulfolene2": (
        "Cheletropic reaction (C01014)", "IUPAC Gold Book",
        "https://goldbook.iupac.org/terms/view/C01014"),
}


def source_for(key, scope):
    title, publisher, url = REFERENCES[key]
    return dict(title=title, publisher=publisher, url=url, scope=scope, checked=None)
