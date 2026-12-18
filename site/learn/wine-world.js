/* Wine Atlas: the Americas, Africa, Asia-Pacific and the Middle East. Same format as wine-europe.js. */
(function () {
  const A = window.WINE_ATLAS, w = A.w;
  A.countries.push(
    {
      id: "840", slug: "usa", name: "United States",
      blurb: "Wine is made in all 50 states, but California makes about 80% of it. Most wines are labeled by grape, and a 1976 blind tasting in Paris put Napa on the world map.",
      regions: [
        {
          slug: "napa", name: "Napa Valley", lat: 38.45, lon: -122.35, climate: "Mediterranean, fog-cooled",
          blurb: "A small valley (about 4% of California's wine) with outsized fame. Morning fog from San Pablo Bay keeps nights cool.",
          wines: [
            w("Napa Valley Cabernet Sauvignon", "red", ["cabernet-sauvignon"], "AVA · Oakville, Rutherford, Stags Leap…", [5, 3, 4, 1],
              "blackcurrant, black cherry, vanilla, mocha, cedar", "Ripe, opulent and polished, usually with plenty of new French oak.", "Steak, short ribs, aged cheddar", { age: "5-25 years" }),
            w("Napa Sauvignon Blanc", "white", ["sauvignon-blanc"], "AVA · sometimes oaked as 'Fumé Blanc'", [3, 4, 1, 1],
              "grapefruit, melon, lemongrass, fig", "Riper and rounder than the Loire's, sometimes with a touch of oak.", "Goat cheese salad, grilled shrimp"),
          ],
        },
        {
          slug: "sonoma", name: "Sonoma County", lat: 38.5, lon: -122.85, climate: "Mediterranean, varied",
          blurb: "Larger and more diverse than Napa, from the foggy Russian River Valley to warm Dry Creek.",
          wines: [
            w("Russian River Valley Pinot Noir", "red", ["pinot-noir"], "AVA · fog-cooled", [3, 3, 2, 1],
              "black cherry, cola, raspberry, baking spice", "Ripe, silky and generous New World Pinot.", "Salmon, duck, mushroom dishes"),
            w("Sonoma Coast Chardonnay", "white", ["chardonnay"], "AVA", [4, 4, 1, 1],
              "lemon curd, pear, hazelnut, toast", "A balance of California richness and coastal freshness.", "Roast chicken, crab, lobster"),
            w("Dry Creek Valley Zinfandel", "red", ["zinfandel"], "AVA · old vines", [5, 3, 3, 1],
              "blackberry jam, raspberry, black pepper, licorice", "California's heritage grape: jammy, spicy and high in alcohol.", "Barbecue ribs, burgers, pizza"),
          ],
        },
        {
          slug: "central-coast", name: "Central Coast", lat: 35.2, lon: -120.6, climate: "Cool coastal to warm inland",
          blurb: "From Paso Robles' hot limestone hills to Santa Barbara's east-west valleys, which channel cold Pacific air inland.",
          wines: [
            w("Sta. Rita Hills Pinot Noir", "red", ["pinot-noir"], "AVA · Santa Barbara County", [3, 4, 2, 1],
              "cranberry, pomegranate, rose, spice", "Bright, taut Pinot from one of California's coolest spots.", "Salmon, pork tenderloin"),
            w("Paso Robles Rhône Blend (GSM)", "red", ["grenache", "syrah", "mourvedre"], "AVA", [5, 3, 3, 1],
              "blackberry, plum, garrigue, pepper", "Ripe, sun-drenched Rhône-style blend.", "Grilled lamb, barbecue"),
          ],
        },
        {
          slug: "willamette", name: "Willamette Valley", lat: 45.15, lon: -123.1, climate: "Cool maritime",
          blurb: "Oregon's heartland, with a latitude similar to Burgundy's, became America's most famous Pinot Noir region.",
          wines: [
            w("Willamette Valley Pinot Noir", "red", ["pinot-noir"], "AVA · Dundee Hills, Eola-Amity Hills…", [3, 4, 2, 1],
              "red cherry, cranberry, earth, forest floor", "Between Burgundy and California in style: earthy and fresh.", "Salmon, mushrooms, roast chicken"),
            w("Oregon Pinot Gris", "white", ["pinot-gris"], "AVA", [3, 4, 1, 1],
              "pear, apple, melon, almond", "Fuller than Italian Pinot Grigio, crisper than Alsace.", "Seafood, Thai food"),
          ],
        },
        {
          slug: "washington", name: "Columbia Valley (Washington)", lat: 46.25, lon: -119.4, climate: "Desert continental",
          blurb: "East of the Cascade Mountains, an irrigated desert with long summer days and cold nights. The second-largest US wine state.",
          wines: [
            w("Washington Cabernet Sauvignon", "red", ["cabernet-sauvignon", "merlot"], "AVA · Red Mountain, Walla Walla…", [4, 4, 4, 1],
              "blackberry, black cherry, cocoa, sage", "Ripe fruit with fresh acidity, a bridge between Napa and Bordeaux.", "Steak, lamb"),
            w("Washington Riesling", "white", ["riesling"], "AVA", [2, 4, 1, 2],
              "peach, apricot, lime", "Juicy and fruity; often off-dry.", "Spicy food, pork"),
          ],
        },
        {
          slug: "finger-lakes", name: "Finger Lakes", lat: 42.6, lon: -76.9, climate: "Cool continental, lake-moderated",
          blurb: "Deep glacial lakes in upstate New York moderate harsh winters; ideal for Riesling.",
          wines: [
            w("Finger Lakes Dry Riesling", "white", ["riesling"], "AVA", [2, 5, 1, 1],
              "lime, green apple, slate, white flowers", "Crisp and mineral, often compared to the Mosel and Alsace.", "Trout, Thai food, pork"),
          ],
        },
      ],
    },
    {
      id: "124", slug: "canada", name: "Canada",
      blurb: "Cold winters made Canada the world's largest icewine producer, alongside a fast-growing range of dry wines.",
      regions: [
        {
          slug: "niagara", name: "Niagara Peninsula", lat: 43.15, lon: -79.3, climate: "Cool continental, lake-moderated",
          blurb: "Lake Ontario moderates the climate; winters reliably freeze grapes for icewine.",
          wines: [
            w("Icewine", "sweet", ["vidal", "riesling"], "VQA · grapes picked frozen at -8°C or colder", [4, 5, 1, 5],
              "apricot, mango, honey, candied pineapple", "Pressed while frozen for tiny amounts of syrupy juice: intensely sweet and fresh.", "Fruit desserts, cheesecake, blue cheese"),
          ],
        },
        {
          slug: "okanagan", name: "Okanagan Valley", lat: 49.85, lon: -119.55, climate: "Semi-arid, continental",
          blurb: "British Columbia's lake-filled valley, from desert in the south to cooler sites in the north.",
          wines: [
            w("Okanagan Pinot Noir", "red", ["pinot-noir"], "VQA / BC", [3, 4, 2, 1],
              "red cherry, raspberry, spice", "Bright and fruit-forward, with northern freshness.", "Salmon, duck"),
          ],
        },
      ],
    },
    {
      id: "484", slug: "mexico", name: "Mexico",
      blurb: "The Americas' oldest winemaking country: Spanish settlers planted vines in the 1500s.",
      regions: [
        {
          slug: "valle-de-guadalupe", name: "Valle de Guadalupe", lat: 32.1, lon: -116.6, climate: "Mediterranean, Pacific-cooled",
          blurb: "Baja California's wine valley near Ensenada, making most of Mexico's wine.",
          wines: [
            w("Valle de Guadalupe Red Blend", "red", ["nebbiolo", "tempranillo", "cabernet-sauvignon"], "Baja California", [4, 3, 3, 1],
              "black cherry, dried herbs, salinity, spice", "Ripe and sun-drenched, with a salty edge some attribute to the soils.", "Grilled meats, tacos al pastor, mole"),
          ],
        },
      ],
    },
    {
      id: "032", slug: "argentina", name: "Argentina",
      blurb: "Some of the world's highest vineyards. Vines grow in a desert at the foot of the Andes, watered by snowmelt.",
      regions: [
        {
          slug: "mendoza", name: "Mendoza", lat: -33.0, lon: -68.8, climate: "High-altitude desert",
          blurb: "About 70% of Argentina's wine; vineyards at roughly 600-1,700 m. The Uco Valley is the high, cool frontier.",
          wines: [
            w("Mendoza Malbec", "red", ["malbec"], "GI · Luján de Cuyo, Uco Valley", [4, 3, 3, 1],
              "plum, blackberry, violet, cocoa", "Plush, purple and velvety, with altitude-fresh acidity.", "Asado (grilled beef), empanadas", { age: "2-12 years" }),
            w("Mendoza Cabernet Sauvignon", "red", ["cabernet-sauvignon"], "GI", [4, 3, 4, 1],
              "blackcurrant, red pepper, mint", "Ripe and structured, often with a herbal lift.", "Grilled steak"),
          ],
        },
        {
          slug: "salta", name: "Salta (Cafayate)", lat: -26.05, lon: -65.95, climate: "Extreme-altitude desert",
          blurb: "Some of the world's highest commercial vineyards, above 3,000 m in places. Intense sun, cool nights.",
          wines: [
            w("Torrontés", "white", ["torrontes"], "Cafayate / Calchaquí Valleys", [2, 3, 1, 1],
              "rose, peach, lemon zest, jasmine", "Smells sweet like Muscat but finishes dry.", "Empanadas, spicy food, ceviche"),
          ],
        },
        {
          slug: "patagonia", name: "Patagonia", lat: -38.95, lon: -68.0, climate: "Cool, windy desert",
          blurb: "Argentina's southernmost vineyards (Neuquén, Río Negro), with wind and cold nights giving elegance.",
          wines: [
            w("Patagonian Pinot Noir", "red", ["pinot-noir"], "Río Negro / Neuquén", [3, 4, 2, 1],
              "red cherry, raspberry, earth", "Fresh and elegant compared with northern Argentina's reds.", "Lamb, trout"),
          ],
        },
      ],
    },
    {
      id: "152", slug: "chile", name: "Chile",
      blurb: "A long, thin strip between the Andes and the cold Pacific. Isolated enough that phylloxera, the vine-killing louse, never arrived.",
      regions: [
        {
          slug: "maipo", name: "Maipo Valley", lat: -33.65, lon: -70.7, climate: "Mediterranean",
          blurb: "Just south of Santiago, Chile's historic home of Cabernet Sauvignon.",
          wines: [
            w("Maipo Cabernet Sauvignon", "red", ["cabernet-sauvignon"], "DO · Alto Maipo near the Andes", [4, 4, 4, 1],
              "blackcurrant, mint, eucalyptus, cedar", "Ripe blackcurrant with a signature minty, eucalyptus freshness.", "Grilled beef, lamb"),
          ],
        },
        {
          slug: "colchagua", name: "Colchagua Valley", lat: -34.65, lon: -71.25, climate: "Warm Mediterranean",
          blurb: "Part of the Rapel Valley, known for full-bodied reds and Carmenère.",
          wines: [
            w("Carmenère", "red", ["carmenere"], "DO", [4, 3, 3, 1],
              "red pepper, blackberry, paprika, cocoa", "Chile's signature grape: dark fruit with a green-pepper, smoky spice.", "Chili con carne, grilled vegetables, empanadas"),
          ],
        },
        {
          slug: "casablanca", name: "Casablanca Valley", lat: -33.32, lon: -71.4, climate: "Cool coastal",
          blurb: "Between Santiago and the coast, cooled by the Pacific's Humboldt Current and morning fog.",
          wines: [
            w("Casablanca Sauvignon Blanc", "white", ["sauvignon-blanc"], "DO", [2, 5, 1, 1],
              "lime, grapefruit, cut grass, jalapeño", "Zesty and herbal, with mouth-watering acidity.", "Ceviche, goat cheese, oysters"),
          ],
        },
        {
          slug: "maule-itata", name: "Maule & Itata", lat: -36.2, lon: -72.2, climate: "Mediterranean, rain-fed",
          blurb: "The south's old, unirrigated bush vines (some over 100 years old), revived by a new generation of growers.",
          wines: [
            w("Old-vine País", "red", ["pais"], "Secano Interior / Itata", [2, 4, 2, 1],
              "red berries, earth, dried flowers", "Light, rustic and fresh, from the grape the Spanish brought in the 1500s.", "Charcuterie, roast chicken"),
            w("Maule Carignan (VIGNO)", "red", ["carignan"], "VIGNO · dry-farmed old vines", [4, 5, 3, 1],
              "sour cherry, blackberry, spice", "Bright acid and concentration from old, dry-farmed vines.", "Lamb, sausages"),
          ],
        },
      ],
    },
    {
      id: "858", slug: "uruguay", name: "Uruguay",
      blurb: "South America's fourth-largest producer, with an Atlantic-cooled climate unlike its neighbors'.",
      regions: [
        {
          slug: "canelones", name: "Canelones", lat: -34.5, lon: -56.2, climate: "Humid maritime",
          blurb: "Near Montevideo; most of the country's vineyards. Basque immigrants brought Tannat to Uruguay in 1870.",
          wines: [
            w("Uruguayan Tannat", "red", ["tannat"], "Canelones", [4, 4, 5, 1],
              "black plum, raspberry, smoke, licorice", "Powerful tannin, softened by the climate; Uruguay's national grape.", "Grilled beef (asado), chivito"),
          ],
        },
      ],
    },
    {
      id: "076", slug: "brazil", name: "Brazil",
      blurb: "A tropical country whose cool southern highlands specialize in sparkling wine.",
      regions: [
        {
          slug: "serra-gaucha", name: "Serra Gaúcha", lat: -29.15, lon: -51.5, climate: "Humid subtropical, highland",
          blurb: "Rio Grande do Sul's hills, settled by Italian immigrants in the 1870s.",
          wines: [
            w("Brazilian Espumante", "sparkling", ["chardonnay", "pinot-noir"], "Traditional and tank methods · Vale dos Vinhedos", [2, 4, 1, 1],
              "green apple, citrus, brioche", "Fresh, fruity sparkling wine; Brazil's strongest category.", "Feijoada, churrasco, aperitif"),
          ],
        },
      ],
    },
    {
      id: "710", slug: "south-africa", name: "South Africa",
      blurb: "Wine since 1659, with mountains, two oceans and some of the world's oldest soils. A meeting point of Old World and New World styles.",
      regions: [
        {
          slug: "stellenbosch", name: "Stellenbosch", lat: -33.93, lon: 18.86, climate: "Mediterranean, ocean-cooled",
          blurb: "The country's most famous district: mountain slopes cooled by False Bay breezes.",
          wines: [
            w("Stellenbosch Cabernet / Bordeaux Blend", "red", ["cabernet-sauvignon", "merlot", "cabernet-franc"], "WO Stellenbosch", [4, 3, 4, 1],
              "blackcurrant, cedar, graphite, fynbos herbs", "Structured and classic in style, between Bordeaux and Napa.", "Lamb, steak, game"),
            w("Pinotage", "red", ["pinotage"], "WO", [4, 3, 3, 1],
              "mulberry, plum, smoke, coffee, banana", "South Africa's own grape: smoky and dark-fruited.", "Braai (barbecue), boerewors, pizza"),
            w("Méthode Cap Classique", "sparkling", ["chardonnay", "pinot-noir"], "Traditional method", [2, 4, 1, 1],
              "lemon, green apple, brioche", "South Africa's bottle-fermented sparkling wine, made since 1971.", "Oysters, sushi, aperitif"),
          ],
        },
        {
          slug: "swartland", name: "Swartland", lat: -33.35, lon: 18.75, climate: "Hot, dry Mediterranean",
          blurb: "Rolling wheat country turned revolutionary wine region, built on old, dry-farmed bush vines.",
          wines: [
            w("Old-vine Chenin Blanc", "white", ["chenin-blanc"], "WO Swartland", [3, 4, 1, 1],
              "quince, baked apple, honey, straw", "Textured and complex: South Africa grows more Chenin than France.", "Roast chicken, curries, pork"),
            w("Swartland Syrah / Rhône Blend", "red", ["syrah", "grenache", "cinsault"], "WO Swartland", [4, 3, 3, 1],
              "blackberry, pepper, dried herbs, smoke", "Fresh, savory and unforced.", "Lamb potjie, grilled meats"),
          ],
        },
        {
          slug: "constantia", name: "Constantia", lat: -34.03, lon: 18.42, climate: "Cool maritime",
          blurb: "Cape Town's southern suburbs: the country's oldest wine region (1685).",
          wines: [
            w("Vin de Constance", "sweet", ["muscat"], "Late harvest Muscat de Frontignan", [4, 4, 1, 5],
              "apricot, orange blossom, honey, spice", "A legend revived: Napoleon is said to have drunk it in exile on St. Helena.", "Fruit tarts, blue cheese"),
          ],
        },
        {
          slug: "hemel-en-aarde", name: "Walker Bay (Hemel-en-Aarde)", lat: -34.37, lon: 19.25, climate: "Cool maritime",
          blurb: "'Heaven and earth': a cool valley near Hermanus and the South Atlantic.",
          wines: [
            w("Hemel-en-Aarde Pinot Noir", "red", ["pinot-noir"], "WO", [3, 4, 2, 1],
              "red cherry, raspberry, earth, spice", "Elegant, Burgundy-like Pinot.", "Duck, mushroom dishes"),
            w("Walker Bay Chardonnay", "white", ["chardonnay"], "WO", [3, 4, 1, 1],
              "lemon, white peach, hazelnut", "Taut and mineral with restrained oak.", "Crayfish, roast chicken"),
          ],
        },
      ],
    },
    {
      id: "036", slug: "australia", name: "Australia",
      blurb: "Some of the world's oldest vines (Barossa Shiraz from the 1840s), because quarantine kept phylloxera out of much of the country. Styles range from bold to very cool-climate.",
      regions: [
        {
          slug: "barossa", name: "Barossa Valley", lat: -34.53, lon: 138.95, climate: "Warm Mediterranean",
          blurb: "Settled by Silesian Lutherans in the 1840s; the heartland of full-throttle Shiraz.",
          wines: [
            w("Barossa Shiraz", "red", ["syrah"], "GI", [5, 3, 4, 1],
              "blackberry, plum, chocolate, licorice, vanilla", "Rich, ripe and generous: the archetypal Aussie Shiraz.", "Barbecued steak, lamb, sausages", { age: "5-25 years" }),
            w("Barossa Old-vine Grenache", "red", ["grenache"], "GI", [4, 3, 2, 1],
              "raspberry, strawberry, spice, herbs", "Juicy and perfumed, from ancient bush vines.", "Pork belly, tagine"),
          ],
        },
        {
          slug: "clare-eden", name: "Clare & Eden Valleys", lat: -34.0, lon: 138.8, climate: "Continental, cool nights",
          blurb: "Higher, cooler valleys beside the Barossa, famous for bone-dry Riesling.",
          wines: [
            w("Dry Riesling", "white", ["riesling"], "Clare Valley / Eden Valley GI", [2, 5, 1, 1],
              "lime, lemon, slate, toast (with age)", "Searingly dry and lime-scented; ages into toasty complexity.", "Thai food, oysters, fish tacos", { age: "3-20 years" }),
          ],
        },
        {
          slug: "coonawarra", name: "Coonawarra", lat: -37.29, lon: 140.83, climate: "Cool maritime",
          blurb: "A cigar-shaped strip of red terra rossa soil over limestone, ideal for Cabernet.",
          wines: [
            w("Coonawarra Cabernet Sauvignon", "red", ["cabernet-sauvignon"], "GI", [4, 4, 4, 1],
              "blackcurrant, mint, cedar, eucalyptus", "Structured, minty Cabernet that ages well.", "Lamb, steak", { age: "5-20 years" }),
          ],
        },
        {
          slug: "hunter", name: "Hunter Valley", lat: -32.75, lon: 151.3, climate: "Warm, humid subtropical",
          blurb: "Near Sydney and one of Australia's oldest regions; humid and rainy at harvest.",
          wines: [
            w("Hunter Valley Sémillon", "white", ["semillon"], "GI · picked early, unoaked", [2, 5, 1, 1],
              "lemon, lemongrass, then toast and honey (with age)", "Low alcohol (around 11%) and austere when young; transforms after a decade without ever seeing oak.", "Oysters, fish, salads", { age: "10-25 years" }),
          ],
        },
        {
          slug: "margaret-river", name: "Margaret River", lat: -33.95, lon: 115.07, climate: "Maritime, Indian Ocean",
          blurb: "Western Australia's coastal region, with a climate often compared to Bordeaux's in a dry year.",
          wines: [
            w("Margaret River Cabernet Sauvignon", "red", ["cabernet-sauvignon", "merlot"], "GI", [4, 4, 4, 1],
              "blackcurrant, bay leaf, cedar, dark chocolate", "Elegant and structured, often Bordeaux-like.", "Lamb rack, steak"),
            w("Margaret River Chardonnay", "white", ["chardonnay"], "GI", [4, 4, 1, 1],
              "white peach, grapefruit, cashew, flint", "Among Australia's finest Chardonnays: powerful yet precise.", "Lobster, roast chicken"),
          ],
        },
        {
          slug: "yarra", name: "Yarra Valley", lat: -37.7, lon: 145.45, climate: "Cool climate",
          blurb: "Victoria's first wine region, near Melbourne; a cool-climate center for Pinot Noir and Chardonnay.",
          wines: [
            w("Yarra Valley Pinot Noir", "red", ["pinot-noir"], "GI", [3, 4, 2, 1],
              "red cherry, strawberry, spice", "Fresh, silky and fragrant.", "Duck, salmon"),
          ],
        },
        {
          slug: "rutherglen", name: "Rutherglen", lat: -36.05, lon: 146.46, climate: "Hot continental",
          blurb: "Gold-rush country in northeast Victoria, home to some of the world's richest fortified wines.",
          wines: [
            w("Rutherglen Muscat", "fortified", ["muscat"], "GI · classified Rutherglen, Classic, Grand, Rare", [5, 3, 1, 5],
              "raisin, toffee, coffee, rose, orange peel", "Brown-skinned Muscat, fortified and aged for years in old barrels: syrupy and sweet.", "Sticky toffee pudding, ice cream"),
          ],
        },
        {
          slug: "tasmania", name: "Tasmania", lat: -41.45, lon: 147.15, climate: "Cool maritime",
          blurb: "Australia's coolest state, an island source of sparkling wine and Pinot Noir.",
          wines: [
            w("Tasmanian Sparkling", "sparkling", ["chardonnay", "pinot-noir"], "Traditional method", [2, 5, 1, 1],
              "lemon, green apple, brioche, red berries", "Racy and fine, made the Champagne way.", "Oysters, smoked salmon"),
          ],
        },
      ],
    },
    {
      id: "554", slug: "new-zealand", name: "New Zealand",
      blurb: "A cool, sunny, maritime country. The 1980s boom in Marlborough Sauvignon Blanc made it famous.",
      regions: [
        {
          slug: "marlborough", name: "Marlborough", lat: -41.52, lon: 173.95, climate: "Cool maritime, very sunny",
          blurb: "The northeast of the South Island makes about three-quarters of New Zealand's wine.",
          wines: [
            w("Marlborough Sauvignon Blanc", "white", ["sauvignon-blanc"], "GI", [2, 5, 1, 1],
              "passion fruit, grapefruit, gooseberry, cut grass, jalapeño", "Explosive tropical and green aromas with zingy acidity: a style copied worldwide.", "Goat cheese, green salads, shellfish"),
            w("Marlborough Pinot Noir", "red", ["pinot-noir"], "GI", [3, 4, 2, 1],
              "red cherry, raspberry, herbs", "Bright, fresh and red-fruited.", "Salmon, lamb"),
          ],
        },
        {
          slug: "central-otago", name: "Central Otago", lat: -45.03, lon: 169.2, climate: "Continental (the only one in NZ)",
          blurb: "One of the world's southernmost wine regions, among snowy mountains and gorges.",
          wines: [
            w("Central Otago Pinot Noir", "red", ["pinot-noir"], "GI", [3, 4, 2, 1],
              "dark cherry, plum, thyme, spice", "Vivid, ripe and herbal, with mountain freshness.", "Lamb, venison, duck"),
          ],
        },
        {
          slug: "hawkes-bay", name: "Hawke's Bay", lat: -39.6, lon: 176.8, climate: "Warm maritime",
          blurb: "North Island's sunny east coast; the Gimblett Gravels make serious reds.",
          wines: [
            w("Hawke's Bay Syrah", "red", ["syrah"], "Gimblett Gravels", [3, 4, 3, 1],
              "blackberry, black pepper, violet", "Peppery, elegant, Northern-Rhône-style Syrah.", "Lamb, venison"),
            w("Hawke's Bay Bordeaux Blend", "red", ["merlot", "cabernet-sauvignon"], "Gimblett Gravels", [4, 4, 3, 1],
              "plum, blackcurrant, cedar", "Polished, medium-to-full reds.", "Beef, lamb"),
          ],
        },
      ],
    },
    {
      id: "422", slug: "lebanon", name: "Lebanon",
      blurb: "One of the oldest winemaking lands (the Phoenicians traded wine across the Mediterranean). Production carried on even through the civil war.",
      regions: [
        {
          slug: "bekaa", name: "Bekaa Valley", lat: 33.85, lon: 35.9, climate: "High-altitude Mediterranean",
          blurb: "A plateau about 1,000 m up between two mountain ranges: hot days, cool nights.",
          wines: [
            w("Bekaa Valley Red Blend", "red", ["cabernet-sauvignon", "cinsault", "carignan"], "Bekaa", [4, 3, 3, 1],
              "dried cherry, spice, leather, cedar", "Spicy, savory blends; Château Musar made the style famous.", "Lamb kofta, mezze, grilled meats", { age: "10-30 years" }),
            w("Obaideh White", "white", ["obaideh"], "Bekaa", [3, 3, 1, 1],
              "lemon, honey, almond", "Gently textured white from an indigenous grape.", "Mezze, grilled fish"),
          ],
        },
      ],
    },
    {
      id: "156", slug: "china", name: "China",
      blurb: "Now among the world's largest grape-growing countries, with fast-improving wines.",
      regions: [
        {
          slug: "ningxia", name: "Ningxia (Helan Mountain)", lat: 38.5, lon: 106.0, climate: "High desert, harsh winters",
          blurb: "At the foot of the Helan Mountains; vines are buried in soil each winter to survive the cold.",
          wines: [
            w("Ningxia Cabernet / Marselan", "red", ["cabernet-sauvignon", "marselan"], "Helan Mountain East", [4, 3, 4, 1],
              "blackcurrant, red cherry, spice, mint", "Ripe yet fresh, Bordeaux-style reds.", "Peking duck, lamb skewers, braised beef"),
          ],
        },
      ],
    },
    {
      id: "392", slug: "japan", name: "Japan",
      blurb: "A humid, typhoon-prone climate; Japanese wine pairs naturally with delicate Japanese cuisine.",
      regions: [
        {
          slug: "yamanashi", name: "Yamanashi", lat: 35.66, lon: 138.57, climate: "Humid continental, sheltered",
          blurb: "Below Mount Fuji, the heart of Japanese winemaking and home of Koshu.",
          wines: [
            w("Koshu", "white", ["koshu"], "GI Yamanashi", [1, 4, 1, 1],
              "yuzu, white peach, jasmine, light minerals", "Delicate, light and low-alcohol: built for sushi and tempura.", "Sushi, tempura, sashimi"),
          ],
        },
      ],
    },
  );
})();
