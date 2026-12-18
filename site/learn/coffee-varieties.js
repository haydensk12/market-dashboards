/* Coffee Atlas: roast levels, processing methods, varieties and brew methods. Loaded before the origin files.
   Every variety slug used by a coffee should have an entry here (unknown slugs still display, title-cased). */
(function () {
  const C = (window.COFFEE_ATLAS = window.COFFEE_ATLAS || { countries: [] });

  // Coffee helper used by the origin files:
  // c(name, process, varieties, best roasts, [body, acidity, sweetness] 1-5, "note, note", tasting,
  //   "at light | at medium | at dark", brews, {note})
  C.c = (name, process, varieties, best, style, notes, tasting, roast, brews, extra) => {
    const [light, medium, dark] = roast.split(/\s*\|\s*/);
    return Object.assign({ name, process, varieties, best, style, notes: notes.split(/\s*,\s*/), tasting,
      roast: { light, medium, dark }, brews }, extra || {});
  };

  C.roasts = {
    light: {
      label: "Light roast", short: "Light",
      desc: "Bright, fruity and floral: the beans taste most like where they grew.",
      temp: "About 196–205°C (385–400°F), stopped at or just after first crack",
      looks: "Cinnamon to light brown, dry surface with no oil",
      taste: "High acidity, light body, tea-like clarity. Fruit, flowers, citrus and honey come through; little roast bitterness.",
      brews: ["pourover", "aeropress", "drip"],
      tip: "Best for high-grown, washed or carefully processed coffees whose origin flavors are worth showing off.",
    },
    medium: {
      label: "Medium roast", short: "Medium",
      desc: "Balanced and sweet: caramel and chocolate with some origin fruit left.",
      temp: "About 210–220°C (410–430°F), well after first crack, before second",
      looks: "Medium brown, still mostly dry",
      taste: "Medium acidity and body. Sugars caramelize into caramel, nut and milk-chocolate flavors while some fruit remains.",
      brews: ["drip", "espresso", "aeropress", "moka", "ibrik"],
      tip: "The crowd-pleaser and the most common café roast; forgiving across almost every brew method.",
    },
    dark: {
      label: "Dark roast", short: "Dark",
      desc: "Bold, smoky and bittersweet: roast flavor takes over from origin.",
      temp: "About 225–240°C (437–465°F), into or past second crack",
      looks: "Dark brown to nearly black, oily sheen",
      taste: "Low acidity, heavy body, bittersweet. Dark chocolate, molasses, toast and smoke; origin character fades.",
      brews: ["frenchpress", "espresso", "moka", "coldbrew", "phin"],
      tip: "Suits low-acid, heavy-bodied beans that hold up to heat, and drinks with milk and sugar.",
    },
  };

  C.processes = {
    washed: { label: "Washed", desc: "Fruit removed before drying: clean, bright and transparent cups that show acidity and origin." },
    natural: { label: "Natural (dry)", desc: "Whole cherries dried in the sun with the fruit on: heavier body, jammy berry and winey sweetness." },
    honey: { label: "Honey / pulped natural", desc: "Skin removed but some sticky fruit (mucilage) left on while drying: between washed and natural, very sweet." },
    "wet-hulled": { label: "Wet-hulled (giling basah)", desc: "Indonesian method: parchment stripped while beans are still wet, giving a heavy, earthy, low-acid cup." },
    monsooned: { label: "Monsooned", desc: "Indian green beans exposed to monsoon winds for months: they swell and turn pale, losing acidity for a mellow, spicy cup." },
    anaerobic: { label: "Anaerobic", desc: "Fermented in sealed, oxygen-free tanks before drying: experimental, intense and often boozy-fruity." },
  };

  // name, species, origin, one-line description, typical flavors
  const v = (name, species, origin, desc, notes) => ({ name, species, origin, desc, notes });
  C.varieties = {
    heirloom: v("Ethiopian heirloom", "Arabica", "Ethiopia", "Thousands of wild and local landraces in Arabica's birthplace, often grown mixed together: the most genetically diverse coffee on earth.", "jasmine, bergamot, stone fruit, berries"),
    typica: v("Typica", "Arabica", "Yemen via Java", "One of the two original cultivated lines, carried from Yemen to Java and on to the Caribbean and Latin America. Low-yielding but clean and sweet.", "clean, sweet, mild citrus, chocolate"),
    bourbon: v("Bourbon", "Arabica", "Réunion (Île Bourbon)", "The other founding line, closely related to Typica (probably its offspring), taken from Yemen to Réunion in the early 1700s. Prized for sweetness and complexity; comes in red and yellow forms ('Pink Bourbon' has turned out to be a separate, Ethiopian-type variety).", "caramel, red fruit, sweet acidity"),
    "yellow-bourbon": v("Yellow Bourbon", "Arabica", "Brazil", "A Bourbon whose cherries ripen yellow; especially sweet and common in Brazil.", "caramel, honey, orange"),
    caturra: v("Caturra", "Arabica", "Brazil", "A compact dwarf mutation of Bourbon that can be planted densely; a Latin American workhorse.", "bright citrus, caramel"),
    catuai: v("Catuaí", "Arabica", "Brazil", "A cross of Mundo Novo and Caturra: short, productive and wind-resistant.", "chocolate, nut, mild fruit"),
    "mundo-novo": v("Mundo Novo", "Arabica", "Brazil", "Natural Typica × Bourbon cross that is tall, vigorous and the backbone of Brazilian production.", "nut, chocolate, low acidity"),
    castillo: v("Castillo", "Arabica", "Colombia", "Bred by Colombia's coffee research center to resist leaf rust; now much of Colombia's crop.", "citrus, caramel, red fruit"),
    geisha: v("Geisha / Gesha", "Arabica", "Gesha, Ethiopia", "Collected in Ethiopia, made famous in Panama in 2004; delicate, tea-like and among the most expensive coffees sold.", "jasmine, bergamot, peach, papaya"),
    sl28: v("SL28", "Arabica", "Kenya (Scott Labs)", "Selected in 1930s Kenya for drought tolerance; famous for intense blackcurrant and citrus acidity.", "blackcurrant, grapefruit, tomato"),
    sl34: v("SL34", "Arabica", "Kenya (Scott Labs)", "Sister selection to SL28 that does well in wetter, higher farms; heavy and complex.", "blackberry, plum, citrus"),
    sl14: v("SL14", "Arabica", "Kenya (Scott Labs)", "Drought-tolerant Kenyan selection widely grown on Uganda's Mount Elgon.", "red fruit, chocolate"),
    "ruiru-11": v("Ruiru 11", "Arabica", "Kenya", "Disease-resistant hybrid released in 1985; often grown alongside SL28 and SL34.", "citrus, berries"),
    batian: v("Batian", "Arabica", "Kenya", "Kenya's 2010 disease-resistant release, bred to taste like the SL varieties.", "blackcurrant, citrus"),
    kent: v("Kent", "Arabica", "India", "Early rust-tolerant Typica selection from India, also planted in East Africa.", "cocoa, spice"),
    "villa-sarchi": v("Villa Sarchí", "Arabica", "Costa Rica", "Dwarf Bourbon mutation from Costa Rica's West Valley that thrives at altitude in wind.", "honey, stone fruit, bright acidity"),
    pacamara: v("Pacamara", "Arabica", "El Salvador", "Pacas × Maragogipe cross with huge beans and bold, savory-fruity character.", "grapefruit, chocolate, herbs, tropical fruit"),
    lempira: v("Lempira", "Arabica", "Honduras", "Catimor-type variety bred in Honduras for leaf-rust resistance, which has since broken down.", "chocolate, caramel"),
    sidra: v("Sidra", "Arabica", "Ecuador", "Probably Bourbon × Typica (or an Ethiopian line) from Ecuador; floral and fruit-forward, a competition favorite.", "floral, peach, honey"),
    catimor: v("Catimor", "Arabica (hybrid)", "Portugal / Brazil", "Caturra crossed with Timor Hybrid (which carries Robusta genes) for leaf-rust resistance; productive, used across Asia.", "cocoa, herbal, earthy"),
    s795: v("S795", "Arabica", "India", "Indian selection (Kent × S288) planted across India and Indonesia.", "chocolate, spice, mild fruit"),
    yemenia: v("Yemenia", "Arabica", "Yemen", "Yemen's ancestral varieties (Udaini, Dawairi, Tuffahi…), identified in 2020 as a distinct genetic group.", "dried fruit, wine, spice"),
    robusta: v("Robusta (Canephora)", "Robusta", "Central and West Africa", "A separate species: hardy, low-grown, with nearly twice Arabica's caffeine. Earthy and bitter, but adds crema and punch to espresso blends.", "dark chocolate, peanut, earth, wood"),
  };

  // Brew methods. picks: "country/region/coffee-slug" plus why that origin suits the method.
  C.brews = {
    espresso: {
      name: "Espresso", icon: "☕",
      what: "Hot water forced through a tight puck of finely ground coffee at about 9 bar of pressure.",
      grind: "Fine (like table salt or finer)", ratio: "About 1:2 (18 g in → 36 g out)", temp: "90–94°C (195–201°F)", time: "25–30 seconds",
      roast: ["medium", "dark"],
      why: "Pressure concentrates everything, including acidity, so very bright light roasts can taste sour. Medium-to-dark beans with low acidity, heavy body and chocolate-nut sweetness give a rounded shot, thick crema and stand up to milk.",
      picks: [
        ["brazil/sul-de-minas/sul-de-minas-natural", "The classic espresso base: low acidity, nutty-chocolate sweetness and heavy body from natural processing."],
        ["colombia/antioquia/antioquia-excelso", "Balanced and caramel-sweet; works alone or as the backbone of a blend."],
        ["guatemala/antigua/antigua-washed", "Cocoa and spice with enough body for milk drinks."],
        ["ethiopia/harrar/harrar-longberry-natural", "For a fruity single-origin shot: blueberry jam and cocoa that survive the pressure."],
        ["uganda/mount-elgon/ugandan-robusta", "A little Robusta in a blend adds crema, body and caffeine, as Italian roasters do."],
      ],
    },
    pourover: {
      name: "Pour-over", icon: "◡",
      what: "Water poured by hand over grounds in a paper filter cone (V60, Kalita, Chemex) and dripped straight through.",
      grind: "Medium-fine (like sand)", ratio: "1:15–1:17 (15 g to 250 g water)", temp: "92–96°C (198–205°F)", time: "2.5–4 minutes",
      roast: ["light"],
      why: "The paper filter removes oils and fine particles, giving a clean, tea-like cup with the most clarity of any method. That shows off delicate floral and fruit flavors, so it rewards light roasts of high-grown, washed coffees.",
      picks: [
        ["ethiopia/yirgacheffe/yirgacheffe-washed", "Jasmine, bergamot and lemon: the textbook pour-over coffee."],
        ["kenya/nyeri/nyeri-aa", "Juicy blackcurrant and grapefruit acidity that a filter makes sparkle."],
        ["panama/boquete/panama-geisha-washed", "Delicate, perfumed Geisha; heavier methods would bury it."],
        ["colombia/narino/narino-supremo", "Very high farms give crisp lime and red-apple brightness."],
        ["costa-rica/tarrazu/tarrazu-washed", "Clean citrus and honey with a sweet finish."],
      ],
    },
    frenchpress: {
      name: "French press", icon: "▥",
      what: "Coarse grounds steeped in hot water, then separated by pressing a metal mesh filter down.",
      grind: "Coarse (like sea salt)", ratio: "1:12–1:15", temp: "93–96°C (200–205°F)", time: "4 minutes, then press",
      roast: ["medium", "dark"],
      why: "The metal mesh lets oils and fine particles through, giving a heavy, rich, full-bodied cup. Earthy, chocolatey, low-acid beans shine; delicate florals get lost in the texture.",
      picks: [
        ["indonesia/sumatra-gayo/sumatra-gayo-wet-hulled", "Syrupy body, cedar and dark chocolate: made for immersion."],
        ["guatemala/antigua/antigua-washed", "Cocoa, spice and toffee with a full texture."],
        ["brazil/cerrado-mineiro/cerrado-mineiro-pulped-natural", "Hazelnut and cocoa, low acidity, smooth and sweet."],
        ["papua-new-guinea/western-highlands/waghi-valley-washed", "Heavy body with tropical fruit and cedar."],
        ["indonesia/sulawesi-toraja/sulawesi-toraja", "Spicy, earthy and rich with a long finish."],
      ],
    },
    aeropress: {
      name: "AeroPress", icon: "⊓",
      what: "A short steep in a plastic chamber, then pressed by hand through a paper (or metal) filter.",
      grind: "Fine to medium", ratio: "1:12–1:16 (or strong and diluted)", temp: "80–92°C (175–198°F)", time: "1.5–2.5 minutes",
      roast: ["light", "medium"],
      why: "Immersion gives body while the paper filter keeps it clean, and it forgives mistakes, so it suits almost any coffee. Sweet, fruity light-to-medium roasts are the sweet spot.",
      picks: [
        ["ethiopia/guji/guji-natural", "Strawberry and mango: the press adds body without losing fruit."],
        ["rwanda/lake-kivu/lake-kivu-washed-bourbon", "Red apple, orange and black tea, sweet and juicy."],
        ["colombia/huila/huila-washed", "Panela sweetness and red fruit, good at any recipe."],
        ["guatemala/huehuetenango/huehuetenango-washed", "Stone fruit and a winey brightness."],
      ],
    },
    drip: {
      name: "Drip machine", icon: "▽",
      what: "An automatic brewer that showers hot water over a flat or cone filter basket.",
      grind: "Medium (like coarse sand)", ratio: "1:16–1:18 (about 2 tbsp per 6 oz)", temp: "92–96°C if your machine gets there", time: "4–6 minutes",
      roast: ["medium", "light"],
      why: "A paper-filtered, everyday cup. Most machines run a little cool and uneven, so balanced, sweet medium roasts from Central and South America are the most forgiving and taste good by the pot.",
      picks: [
        ["colombia/huila/huila-washed", "Caramel, red fruit and orange: balanced and crowd-pleasing."],
        ["honduras/marcala/marcala-washed", "Caramel, apple and milk chocolate; great value."],
        ["peru/cajamarca/cajamarca-washed", "Gentle, sweet and often organic and Fair Trade."],
        ["costa-rica/tarrazu/tarrazu-washed", "Bright and clean if you like a livelier pot."],
      ],
    },
    moka: {
      name: "Moka pot", icon: "⌂",
      what: "A stovetop pot that pushes boiling water up through a basket of grounds with steam pressure (1–2 bar).",
      grind: "Fine-medium (finer than drip, coarser than espresso)", ratio: "Fill the basket level; about 1:7", temp: "Start with hot water, medium-low heat", time: "Stop as soon as it gurgles",
      roast: ["medium", "dark"],
      why: "Very hot and concentrated, close to espresso but harsher. Low-acid, chocolatey medium-dark beans stay sweet; bright light roasts tend to turn sharp and sour.",
      picks: [
        ["brazil/sul-de-minas/sul-de-minas-natural", "Nutty, chocolatey and forgiving under high heat."],
        ["india/chikmagalur/chikmagalur-washed-arabica", "Low-acid cocoa and spice, the same beans behind South India's strong filter coffee."],
        ["mexico/chiapas/chiapas-washed", "Soft chocolate and nut; smooth with milk."],
        ["honduras/copan/copan-washed", "Toffee and chocolate with good body."],
      ],
    },
    coldbrew: {
      name: "Cold brew", icon: "❄",
      what: "Coarse grounds steeped in cold or room-temperature water for many hours, then filtered and served over ice or diluted.",
      grind: "Extra coarse", ratio: "1:4–1:8 concentrate, diluted about 1:1", temp: "Cold or room temperature", time: "12–24 hours",
      roast: ["medium", "dark"],
      why: "Cold water extracts few acids and bitter compounds, so cold brew is naturally smooth and mellow and mutes bright fruit. Chocolatey, nutty, low-acid beans give it the most flavor.",
      picks: [
        ["brazil/mogiana/mogiana-yellow-bourbon", "Caramel, almond and cocoa: tastes like a chocolate drink."],
        ["colombia/antioquia/antioquia-excelso", "Milk chocolate and nut, smooth over ice."],
        ["indonesia/sumatra-mandheling/sumatra-mandheling", "Earthy, syrupy and very low acid; great with milk."],
        ["mexico/chiapas/chiapas-washed", "Soft chocolate and light citrus."],
      ],
    },
    phin: {
      name: "Vietnamese phin", icon: "▤",
      what: "A small metal drip filter set on a cup: hot water drips slowly through a dense bed of grounds, traditionally onto sweetened condensed milk.",
      grind: "Medium-coarse", ratio: "About 1:5 (strong)", temp: "Just off the boil", time: "4–5 minutes",
      roast: ["dark"],
      why: "Made for dark-roasted Robusta: its bitterness and huge body cut through condensed milk and ice (cà phê sữa đá).",
      picks: [
        ["vietnam/central-highlands/dak-lak-robusta", "The authentic choice: dark chocolate, roasted nut and serious caffeine."],
        ["uganda/mount-elgon/ugandan-robusta", "Another strong, earthy Robusta that loves milk."],
      ],
    },
    ibrik: {
      name: "Turkish coffee (cezve)", icon: "♨",
      what: "Powder-fine coffee simmered with water (and often sugar and cardamom) in a small pot, then served unfiltered.",
      grind: "Powder (finest setting)", ratio: "About 1:10", temp: "Heated slowly until it foams; never boiled hard", time: "3–4 minutes",
      roast: ["medium", "dark"],
      why: "Unfiltered and thick, so spicy, winey, full-bodied beans fit. Yemeni and Ethiopian coffees are the historic match, since the drink grew up around the Red Sea trade.",
      picks: [
        ["yemen/haraz/yemen-haraz-natural", "Dried fruit, spice and wine: coffee as it was first traded."],
        ["ethiopia/harrar/harrar-longberry-natural", "Blueberry and cardamom-like spice."],
        ["brazil/sul-de-minas/sul-de-minas-natural", "Smooth, sweet everyday choice."],
      ],
    },
  };
})();
