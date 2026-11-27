"""Narration script: one entry per scene. `extra` = seconds added after the VO (for gags / music)."""

SCENES = [
    dict(id='coldopen', extra=0.6,
         vo="France, thirteen fifty-eight. A lord sits tied to a chair, above a pile of burning logs. "
            "Just three days ago, he owned everything you can see."),
    dict(id='castle', extra=0.4,
         vo="His name was Lord Bertrand of Valcourt. He owned the land, the mill, the river... "
            "and, as far as he was concerned, the people too."),
    dict(id='field', extra=0.4,
         vo="Every harvest, his tax collector took half of the grain. "
            "A week later, he came back for the other half."),
    dict(id='feast', extra=1.4,
         vo="While the village went hungry, Bertrand threw feasts that lasted for days. "
            "He once ate an entire roast pig... before lunch."),
    dict(id='forge', extra=0.6,
         vo="But hunger makes people brave. A blacksmith named Jacques began asking a very dangerous question. "
            "What if we just... said no?"),
    dict(id='march', extra=0.3,
         vo="One night, five hundred villagers marched up the hill, carrying torches, pitchforks, "
            "and three years' worth of anger."),
    dict(id='gate', extra=1.2,
         vo="The castle guards took one look at the crowd... and ran."),
    dict(id='barrel', extra=0.8,
         vo="They found Lord Bertrand hiding inside a wine barrel. Still wearing his crown."),
    dict(id='trial', extra=0.4,
         vo="At the trial, Jacques simply read out Bertrand's own law. "
            "Whoever steals bread from the people, shall sit upon the fire chair."),
    dict(id='firechair', extra=3.4,
         vo="And Bertrand had stolen every loaf of bread in the valley."),
    dict(id='dawn', extra=0.8,
         vo="By morning, the fields belonged to the people who worked them. "
            "And every lord in France learned a simple lesson. The people you rule... can also judge you."),
    dict(id='title', extra=4.5, vo=""),
]
PRE = 0.35  # silence before VO in each scene
