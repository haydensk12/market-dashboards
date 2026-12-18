/* Wine Atlas: Europe. Country id = ISO 3166 numeric (matches the world map). Region lat/lon = approximate center.
   style = [body, acidity, tannin, sweetness], each 1 (low) to 5 (high). */
(function () {
  const A = window.WINE_ATLAS, w = A.w;
  A.countries.push(
    {
      id: "250", slug: "france", name: "France",
      blurb: "The benchmark for most of the world's classic styles. France's appellation (AOC) system ties each wine to a place, its grapes and its methods, and many famous grapes began here.",
      regions: [
        {
          slug: "bordeaux", name: "Bordeaux", lat: 44.9, lon: -0.5, climate: "Maritime",
          blurb: "Blends rather than single grapes. The Gironde estuary splits the gravel-soiled Left Bank (Cabernet Sauvignon) from the clay-and-limestone Right Bank (Merlot).",
          wines: [
            w("Pauillac", "red", ["cabernet-sauvignon", "merlot", "cabernet-franc"], "AOC · Left Bank, home to three of the five First Growths (1855 classification, revised 1973)", [5, 3, 5, 1],
              "blackcurrant, cedar, graphite, tobacco, pencil shavings", "Firm, structured and long; tight when young, it opens into cedar and cigar box after a decade or more.", "Lamb, ribeye, hard aged cheeses", { age: "10-40 years" }),
            w("Saint-Émilion", "red", ["merlot", "cabernet-franc"], "AOC · Right Bank, limestone plateau", [4, 3, 4, 1],
              "plum, black cherry, violet, truffle", "Rounder and plusher than the Left Bank, with Merlot's softness and Cabernet Franc's perfume.", "Duck, mushrooms, roast beef", { age: "5-25 years" }),
            w("Pessac-Léognan Blanc", "white", ["sauvignon-blanc", "semillon"], "AOC · Graves, barrel-fermented dry white", [4, 4, 1, 1],
              "grapefruit, lemon, beeswax, toasted nuts", "Sauvignon's zest wrapped in Sémillon's waxy body and oak: one of the world's great dry white blends.", "Lobster, roast chicken, sole meunière", { age: "3-15 years" }),
            w("Sauternes", "sweet", ["semillon", "sauvignon-blanc"], "AOC · grapes shriveled by noble rot (botrytis)", [5, 4, 1, 5],
              "apricot, honey, marmalade, saffron, crème brûlée", "Lusciously sweet yet fresh, because autumn mists bring noble rot that concentrates sugar and acid.", "Foie gras, Roquefort, fruit tarts", { age: "10-50+ years" }),
          ],
        },
        {
          slug: "burgundy", name: "Burgundy", lat: 47.05, lon: 4.8, climate: "Continental",
          blurb: "One red grape (Pinot Noir), one white (Chardonnay), and a patchwork of vineyards ranked from regional to Grand Cru. The idea of terroir was refined here by medieval monks.",
          wines: [
            w("Gevrey-Chambertin", "red", ["pinot-noir"], "AOC · Côte de Nuits, nine Grand Cru vineyards", [3, 4, 3, 1],
              "black cherry, raspberry, earth, game, forest floor", "Among the most powerful red Burgundies: dark-fruited and savory, with silky tannin.", "Coq au vin, beef bourguignon, Époisses", { age: "5-20 years" }),
            w("Meursault", "white", ["chardonnay"], "AOC · Côte de Beaune", [4, 3, 1, 1],
              "butter, hazelnut, ripe lemon, toast", "The richest of the Côte de Beaune whites: round and nutty, yet with real mineral tension.", "Lobster, chicken in cream sauce, Comté", { age: "4-15 years" }),
            w("Chablis", "white", ["chardonnay"], "AOC · northern Burgundy, Kimmeridgian limestone", [2, 5, 1, 1],
              "green apple, lemon, oyster shell, flint", "Chardonnay at its leanest: little or no new oak, high acid and a stony, saline finish.", "Oysters, shellfish, goat cheese", { age: "2-15 years" }),
          ],
        },
        {
          slug: "beaujolais", name: "Beaujolais", lat: 46.1, lon: 4.65, climate: "Continental",
          blurb: "Granite hills south of Burgundy given over to Gamay. Ten 'cru' villages make far more serious wines than the famous Nouveau.",
          wines: [
            w("Morgon", "red", ["gamay"], "AOC · Beaujolais cru", [3, 4, 2, 1],
              "sour cherry, plum, violet, granite", "The sturdiest cru: juicy and bright, gaining Pinot-like earthiness with a few years ('it morgonnes').", "Charcuterie, roast pork, picnic food", { age: "2-10 years", note: "Serve slightly cool." }),
            w("Fleurie", "red", ["gamay"], "AOC · Beaujolais cru", [2, 4, 2, 1],
              "raspberry, peony, iris, red cherry", "The most perfumed and delicate cru, as its flowery name suggests.", "Salmon, roast chicken, salads", { age: "1-6 years" }),
          ],
        },
        {
          slug: "champagne", name: "Champagne", lat: 49.05, lon: 4.0, climate: "Cool continental",
          blurb: "The coolest major French region, on chalk. Acidic base wines get a second fermentation in the bottle (the traditional method) and age on their lees for bready complexity.",
          wines: [
            w("Champagne Brut NV", "sparkling", ["chardonnay", "pinot-noir", "pinot-meunier"], "AOC · non-vintage, at least 15 months aging (12 on lees)", [3, 5, 1, 1],
              "green apple, lemon, brioche, toasted almond", "A house blend of several years for a consistent style: crisp, fine bubbles and toasty depth.", "Oysters, fried chicken, potato chips", { age: "Ready now; 1-5 years" }),
            w("Blanc de Blancs", "sparkling", ["chardonnay"], "AOC · 100% Chardonnay, often from the Côte des Blancs", [2, 5, 1, 1],
              "lemon, white flowers, chalk, brioche", "The most precise and elegant style; ages into nutty, honeyed complexity.", "Caviar, sushi, scallops", { age: "2-20 years" }),
            w("Rosé Champagne", "sparkling", ["pinot-noir", "chardonnay", "pinot-meunier"], "AOC · usually made by blending in still red wine", [3, 4, 1, 1],
              "strawberry, raspberry, blood orange, brioche", "Red-fruited and a little fuller; one of the few places blending red into white to make rosé is allowed.", "Salmon, duck, berry desserts"),
          ],
        },
        {
          slug: "loire", name: "Loire Valley", lat: 47.3, lon: 0.6, climate: "Cool maritime to continental",
          blurb: "France's longest river: from Muscadet by the Atlantic, through Chenin Blanc and Cabernet Franc country, to Sauvignon Blanc in Sancerre.",
          wines: [
            w("Sancerre", "white", ["sauvignon-blanc"], "AOC · Central Loire, flint and limestone", [2, 5, 1, 1],
              "grapefruit, gooseberry, cut grass, gunflint", "The classic Old World Sauvignon: taut and mineral rather than tropical.", "Goat cheese (Crottin de Chavignol), trout, asparagus", { age: "1-5 years" }),
            w("Vouvray", "white", ["chenin-blanc"], "AOC · Touraine; made sec, demi-sec, moelleux or sparkling", [3, 5, 1, 2],
              "quince, baked apple, honey, chamomile", "Chenin at its most versatile: dry to sweet, always with a backbone of acidity.", "Pork with apples, Thai dishes, fruit tarts", { age: "3-50 years (sweet)" }),
            w("Chinon", "red", ["cabernet-franc"], "AOC · Touraine", [3, 4, 3, 1],
              "raspberry, violet, graphite, green pepper", "Fragrant, mid-weight Cabernet Franc: earthy and leafy, best served a touch cool.", "Roast pork, grilled sausages, lentils", { age: "2-15 years" }),
            w("Muscadet Sèvre et Maine", "white", ["melon-de-bourgogne"], "AOC · Pays Nantais, often 'sur lie'", [1, 5, 1, 1],
              "lemon, green apple, sea spray, bread dough", "Bone-dry and salty, with creamy texture from months on the lees: the oyster wine.", "Oysters, mussels, fried fish", { age: "1-10 years" }),
          ],
        },
        {
          slug: "northern-rhone", name: "Northern Rhône", lat: 45.15, lon: 4.82, climate: "Continental",
          blurb: "Steep granite terraces above the river. Syrah is the only red grape, sometimes co-fermented with a little white Viognier.",
          wines: [
            w("Côte-Rôtie", "red", ["syrah", "viognier"], "AOC · 'roasted slope'; up to 20% Viognier allowed", [4, 4, 4, 1],
              "blackberry, black olive, violet, bacon, pepper", "Perfumed and savory Syrah, lifted by a dash of co-fermented Viognier.", "Lamb, game birds, grilled meats", { age: "8-25 years" }),
            w("Hermitage", "red", ["syrah"], "AOC · single granite hill", [5, 4, 5, 1],
              "blackcurrant, black pepper, smoked meat, leather", "Dense, brooding and among France's longest-lived reds.", "Venison, beef stew, hard cheese", { age: "10-40 years" }),
            w("Condrieu", "white", ["viognier"], "AOC · 100% Viognier", [4, 2, 1, 1],
              "apricot, peach, honeysuckle, violet", "Viognier's home: lush, heady and best drunk fairly young.", "Lobster, spicy Asian dishes, creamy chicken", { age: "1-5 years" }),
          ],
        },
        {
          slug: "southern-rhone", name: "Southern Rhône", lat: 44.05, lon: 4.85, climate: "Mediterranean",
          blurb: "Warm, windy (the Mistral) and rocky. Grenache-led blends dominate, with Syrah, Mourvèdre and up to 13 permitted grapes in Châteauneuf-du-Pape.",
          wines: [
            w("Châteauneuf-du-Pape", "red", ["grenache", "syrah", "mourvedre", "cinsault"], "AOC · the popes' 14th-century summer seat; galet stones", [5, 3, 3, 1],
              "kirsch, raspberry, garrigue herbs, leather", "Warm, generous and spicy, with the scent of wild Provençal herbs (garrigue).", "Lamb with herbs, cassoulet, roast game", { age: "5-20 years" }),
            w("Côtes du Rhône", "red", ["grenache", "syrah"], "AOC · regional", [3, 3, 3, 1],
              "strawberry, plum, white pepper, herbs", "The region's everyday red: juicy, peppery and great value.", "Pizza, burgers, roast chicken", { age: "1-5 years" }),
          ],
        },
        {
          slug: "alsace", name: "Alsace", lat: 48.2, lon: 7.35, climate: "Continental, dry",
          blurb: "Sheltered by the Vosges mountains, one of France's driest regions. Germanic grapes, labeled by variety, in tall flute bottles.",
          wines: [
            w("Alsace Riesling", "white", ["riesling"], "AOC · dry; 51 Grand Cru sites", [3, 5, 1, 1],
              "lime, green apple, wet stone, petrol (with age)", "Drier and fuller than most German Riesling, with steely acidity.", "Choucroute, trout, pork", { age: "3-20 years" }),
            w("Alsace Gewurztraminer", "white", ["gewurztraminer"], "AOC · often off-dry", [4, 2, 1, 2],
              "lychee, rose, ginger, Turkish delight", "Intensely aromatic and oily-textured; often a touch sweet.", "Munster cheese, spicy Asian dishes, foie gras", { age: "2-10 years" }),
            w("Crémant d'Alsace", "sparkling", ["pinot-blanc", "riesling", "pinot-gris", "chardonnay"], "AOC · traditional method", [2, 4, 1, 1],
              "green apple, pear, white flowers, brioche", "Made the Champagne way at a fraction of the price: crisp and fresh.", "Aperitif, tarte flambée, fried snacks"),
          ],
        },
        {
          slug: "provence", name: "Provence", lat: 43.45, lon: 6.1, climate: "Mediterranean",
          blurb: "The capital of pale, dry rosé: about 90% of what it makes is pink. Bandol on the coast makes serious Mourvèdre reds.",
          wines: [
            w("Côtes de Provence Rosé", "rose", ["grenache", "cinsault", "syrah"], "AOC · pale, dry rosé", [2, 4, 1, 1],
              "strawberry, watermelon, citrus peel, garrigue", "The pale-salmon template the world copies: delicate, dry and refreshing.", "Salade niçoise, grilled fish, bouillabaisse", { age: "Drink young" }),
            w("Bandol Rouge", "red", ["mourvedre", "grenache", "cinsault"], "AOC · at least 50% Mourvèdre, 18 months in oak", [5, 3, 5, 1],
              "blackberry, leather, game, herbs", "Dark, gamey and structured, Mourvèdre at its finest.", "Lamb daube, grilled steak, olive tapenade", { age: "8-25 years" }),
          ],
        },
        {
          slug: "languedoc-roussillon", name: "Languedoc-Roussillon", lat: 43.3, lon: 3.1, climate: "Mediterranean",
          blurb: "France's largest vineyard area, stretching to the Spanish border: hearty reds, salty whites and sweet fortified Grenache.",
          wines: [
            w("Picpoul de Pinet", "white", ["picpoul"], "AOC · beside the Étang de Thau oyster beds", [2, 5, 1, 1],
              "lemon, green apple, sea spray", "Zesty, saline and cheap: built for the local oysters.", "Oysters, mussels, grilled sardines"),
            w("Corbières", "red", ["carignan", "grenache", "syrah"], "AOC · rugged hills near Narbonne", [4, 3, 3, 1],
              "blackberry, black olive, thyme, spice", "Rustic, sun-baked and herbal; old-vine Carignan gives grip.", "Cassoulet, sausages, barbecue"),
            w("Banyuls", "fortified", ["grenache"], "AOC · vin doux naturel, Roussillon coast", [4, 3, 3, 5],
              "raisin, plum, cocoa, coffee, walnut", "Grenache fortified mid-fermentation, then often aged in sunlit glass jars and barrels.", "Chocolate desserts, blue cheese", { age: "Decades" }),
          ],
        },
        {
          slug: "jura", name: "Jura", lat: 46.75, lon: 5.65, climate: "Cool continental",
          blurb: "A small, idiosyncratic region between Burgundy and Switzerland, famous for oxidative whites aged under a veil of yeast.",
          wines: [
            w("Vin Jaune", "white", ["savagnin"], "AOC · at least 6 years 3 months under flor; 62 cl clavelin bottle", [4, 5, 1, 1],
              "walnut, curry spice, green apple, saline", "Savory and nutty like a dry Sherry, but unfortified; can age for a century.", "Comté, chicken with morels in cream", { age: "10-100 years" }),
          ],
        },
      ],
    },
    {
      id: "380", slug: "italy", name: "Italy",
      blurb: "Grapes grow in all 20 regions, and Italy has more native varieties than anywhere else (over 500 documented). DOCG is the top quality tier.",
      regions: [
        {
          slug: "piedmont", name: "Piedmont", lat: 44.65, lon: 8.05, climate: "Continental, foggy autumns",
          blurb: "'Foot of the mountains', ringed by the Alps. Home to Nebbiolo's great wines in the Langhe hills, plus everyday Barbera and sweet, fizzy Moscato.",
          wines: [
            w("Barolo", "red", ["nebbiolo"], "DOCG · at least 38 months aging; 'king of wines'", [4, 5, 5, 1],
              "rose, tar, cherry, licorice, dried herbs", "Pale garnet but fiercely tannic and acidic; decades transform it into roses and truffles.", "Truffle pasta, braised beef, aged cheeses", { age: "10-40 years" }),
            w("Barbaresco", "red", ["nebbiolo"], "DOCG · at least 26 months aging", [4, 5, 4, 1],
              "red cherry, rose, spice, earth", "Barolo's neighbor: often a little more approachable and perfumed.", "Risotto, veal, mushrooms", { age: "8-25 years" }),
            w("Barbera d'Asti", "red", ["barbera"], "DOCG", [3, 5, 2, 1],
              "sour cherry, plum, licorice", "Juicy, high-acid and low-tannin: Piedmont's go-to dinner red.", "Pizza, tomato pasta, salumi", { age: "2-8 years" }),
            w("Moscato d'Asti", "sparkling", ["muscat"], "DOCG · frizzante, about 5.5% alcohol", [1, 3, 1, 4],
              "grape, peach, orange blossom, sage", "Lightly fizzy, low in alcohol and gently sweet: fermentation is stopped early.", "Fruit desserts, panettone, brunch", { age: "Drink young" }),
          ],
        },
        {
          slug: "tuscany", name: "Tuscany", lat: 43.35, lon: 11.25, climate: "Mediterranean, hilly",
          blurb: "Sangiovese country: Chianti's rolling hills and Montalcino. The coast at Bolgheri gave rise to the 'Super Tuscans' made from French grapes.",
          wines: [
            w("Chianti Classico", "red", ["sangiovese"], "DOCG · black rooster symbol; at least 80% Sangiovese", [3, 5, 4, 1],
              "sour cherry, tomato leaf, violet, dried herbs", "Savory and high-acid with dusty tannin, born to go with food.", "Pasta with ragù, bistecca alla fiorentina, pizza", { age: "3-15 years" }),
            w("Brunello di Montalcino", "red", ["sangiovese"], "DOCG · 100% Sangiovese, released in the 5th year after harvest", [4, 4, 5, 1],
              "black cherry, leather, fig, espresso, herbs", "Sangiovese at its most powerful and long-lived.", "Wild boar, roast lamb, Pecorino", { age: "10-30 years" }),
            w("Bolgheri Rosso (Super Tuscan)", "red", ["cabernet-sauvignon", "merlot", "cabernet-franc"], "DOC · coastal; Sassicaia started the movement", [5, 3, 4, 1],
              "blackcurrant, cedar, Mediterranean herbs, cocoa", "Bordeaux grapes in Tuscan sun: polished, rich and modern.", "Grilled steak, lamb chops", { age: "5-25 years" }),
            w("Vin Santo", "sweet", ["trebbiano", "malvasia"], "Traditional · grapes dried on straw mats", [4, 4, 1, 5],
              "dried apricot, hazelnut, caramel, honey", "Amber 'holy wine' made from dried grapes, aged for years in small barrels.", "Cantucci (almond biscotti) for dipping"),
          ],
        },
        {
          slug: "veneto", name: "Veneto", lat: 45.6, lon: 11.6, climate: "Continental to sub-alpine",
          blurb: "From the hills near Verona to the Prosecco slopes north of Venice: one of Italy's most productive regions.",
          wines: [
            w("Amarone della Valpolicella", "red", ["corvina"], "DOCG · grapes air-dried for about 100 days (appassimento)", [5, 3, 4, 2],
              "raisin, black cherry, chocolate, fig, spice", "Rich, high-alcohol (15%+) and nearly dry, made from shriveled grapes.", "Braised meats, aged Parmigiano, risotto all'Amarone", { age: "5-25 years" }),
            w("Prosecco Superiore (Conegliano Valdobbiadene)", "sparkling", ["glera"], "DOCG · tank method (Charmat)", [1, 4, 1, 2],
              "green apple, pear, white peach, acacia", "Fresh, fruity and frothy; second fermentation in tanks keeps the grape's aromas.", "Aperitif, Spritz, light antipasti", { age: "Drink young" }),
            w("Soave Classico", "white", ["garganega"], "DOC · volcanic hills east of Verona", [2, 4, 1, 1],
              "lemon, almond, chamomile, minerals", "Delicate, almond-scented white with a smoky volcanic edge.", "Risotto, seafood, light pasta"),
          ],
        },
        {
          slug: "friuli", name: "Friuli Venezia Giulia", lat: 46.0, lon: 13.4, climate: "Cool, alpine meets Adriatic",
          blurb: "Italy's white-wine heartland on the Slovenian border, and the center of the modern orange-wine revival.",
          wines: [
            w("Friulano (Collio)", "white", ["friulano"], "DOC", [3, 3, 1, 1],
              "pear, almond, meadow herbs", "Floral, gently textured and finished with bitter almond.", "Prosciutto di San Daniele, frittata"),
            w("Ribolla Gialla (skin-fermented)", "orange", ["ribolla-gialla"], "Collio / Oslavia · weeks or months on skins, often in amphora", [3, 4, 3, 1],
              "dried apricot, black tea, orange peel, honey", "Amber and grippy: an ancient method revived here in the late 1990s.", "Spiced dishes, cured meats, mushroom risotto"),
          ],
        },
        {
          slug: "trentino-alto-adige", name: "Trentino-Alto Adige", lat: 46.45, lon: 11.3, climate: "Alpine",
          blurb: "Italy's northernmost wine region, partly German-speaking (South Tyrol). Steep mountain vineyards give crisp whites and fine sparkling wine.",
          wines: [
            w("Trentodoc", "sparkling", ["chardonnay", "pinot-noir"], "DOC · traditional method, mountain grown", [2, 5, 1, 1],
              "lemon, green apple, brioche, almond", "Champagne-method sparkling with alpine freshness.", "Aperitif, fried fish, speck"),
            w("Alto Adige Pinot Bianco", "white", ["pinot-blanc"], "DOC · Südtirol", [2, 4, 1, 1],
              "apple, pear, almond, cream", "Pinot Blanc's finest home: pure, creamy and mountain-fresh.", "Asparagus, trout, veal"),
          ],
        },
        {
          slug: "campania", name: "Campania", lat: 40.95, lon: 14.85, climate: "Mediterranean, inland hills",
          blurb: "The hills around Naples and Avellino, with volcanic soils from Vesuvius. Ancient Greek-era grapes thrive here.",
          wines: [
            w("Taurasi", "red", ["aglianico"], "DOCG · 'Barolo of the South'", [5, 5, 5, 1],
              "black cherry, smoke, leather, ash, tar", "Massive tannin and acid from volcanic hills; needs years.", "Lamb ragù, game, aged Pecorino", { age: "10-30 years" }),
            w("Fiano di Avellino", "white", ["fiano"], "DOCG", [3, 4, 1, 1],
              "pear, hazelnut, honey, smoke", "Textured and nutty; one of Italy's most age-worthy whites.", "Seafood pasta, buffalo mozzarella"),
            w("Greco di Tufo", "white", ["greco"], "DOCG · sulfur-rich volcanic soils", [3, 4, 1, 1],
              "peach, lemon, almond, minerals", "Firm, mineral and slightly bitter-edged.", "Grilled fish, clams"),
          ],
        },
        {
          slug: "sicily", name: "Sicily", lat: 37.55, lon: 14.2, climate: "Mediterranean, hot (cool on Etna)",
          blurb: "The Mediterranean's largest island, from hot plains to the high slopes of Mount Etna, Europe's tallest active volcano.",
          wines: [
            w("Etna Rosso", "red", ["nerello-mascalese"], "DOC · vineyards up to 1,000 m on volcanic soil", [3, 5, 3, 1],
              "red cherry, wild strawberry, volcanic ash, herbs", "Pale, perfumed and mineral: often called a Mediterranean Burgundy.", "Tuna, mushrooms, roast pork"),
            w("Nero d'Avola", "red", ["nero-davola"], "Sicilia DOC", [4, 3, 3, 1],
              "black cherry, plum, licorice, cocoa", "Sicily's generous everyday red: dark and soft.", "Pizza, eggplant caponata, grilled meats"),
            w("Marsala Superiore", "fortified", ["grillo"], "DOC · western Sicily; popularized by English traders in 1773", [4, 3, 1, 3],
              "dried fruit, brown sugar, walnut, vanilla", "Fortified and aged; the best dry versions rival Madeira and Sherry.", "Parmigiano, almond pastries; cooking (veal Marsala)"),
          ],
        },
        {
          slug: "puglia", name: "Puglia", lat: 40.45, lon: 17.6, climate: "Hot Mediterranean",
          blurb: "The flat, sun-baked 'heel' of Italy's boot, producing ripe, generous reds.",
          wines: [
            w("Primitivo di Manduria", "red", ["zinfandel"], "DOC · the same grape as Zinfandel", [5, 3, 3, 1],
              "blackberry jam, dried fig, spice, chocolate", "Ripe, warm and jammy, with high alcohol.", "Barbecue, orecchiette with sausage"),
          ],
        },
        {
          slug: "abruzzo", name: "Abruzzo", lat: 42.3, lon: 14.0, climate: "Mediterranean to mountain",
          blurb: "Between the Apennines and the Adriatic: generous, great-value reds.",
          wines: [
            w("Montepulciano d'Abruzzo", "red", ["montepulciano"], "DOC", [4, 3, 3, 1],
              "black cherry, plum, oregano, licorice", "Deep-colored, soft and easy, with fine everyday value.", "Pizza, lasagna, arrosticini (lamb skewers)"),
          ],
        },
      ],
    },
    {
      id: "724", slug: "spain", name: "Spain",
      blurb: "More land under vine than any other country. Traditional aging categories (Crianza, Reserva, Gran Reserva) tell you how long a wine was aged before release.",
      regions: [
        {
          slug: "rioja", name: "Rioja", lat: 42.45, lon: -2.45, climate: "Continental, Atlantic influence",
          blurb: "Spain's most famous region, along the Ebro river. Long aging in American oak gave classic Rioja its vanilla-and-dill signature.",
          wines: [
            w("Rioja Reserva", "red", ["tempranillo", "grenache"], "DOCa · at least 3 years aging, 1 in oak", [3, 4, 3, 1],
              "cherry, vanilla, dill, leather, tobacco", "Mellow red fruit and sweet American-oak spice.", "Roast lamb, chorizo, Manchego", { age: "5-20 years" }),
            w("Rioja Gran Reserva", "red", ["tempranillo", "grenache"], "DOCa · at least 5 years aging, 2 in oak", [3, 4, 3, 1],
              "dried cherry, leather, cigar box, coconut, forest floor", "Released ready to drink: silky, savory and complex.", "Roast suckling pig, game, aged cheese", { age: "10-30 years" }),
            w("Rioja Blanco", "white", ["viura"], "DOCa", [3, 4, 1, 1],
              "lemon, almond, white flowers; nutty when oak-aged", "Fresh when young; traditional oak-aged versions become nutty and oxidative.", "Seafood paella, hake"),
          ],
        },
        {
          slug: "ribera-del-duero", name: "Ribera del Duero", lat: 41.65, lon: -3.75, climate: "High-altitude continental",
          blurb: "A high plateau (about 800 m) with scorching days and cold nights, which preserve acidity in thick-skinned Tempranillo.",
          wines: [
            w("Ribera del Duero Reserva", "red", ["tempranillo"], "DO · Tempranillo here is called Tinto Fino", [5, 4, 4, 1],
              "blackberry, plum, licorice, cocoa, espresso", "Darker and more powerful than Rioja, usually aged in French oak.", "Roast lamb (lechazo), steak", { age: "5-20 years" }),
          ],
        },
        {
          slug: "priorat", name: "Priorat", lat: 41.2, lon: 0.8, climate: "Mediterranean, mountainous",
          blurb: "Steep terraces of black slate (llicorella) in Catalonia. Revived by a handful of winemakers in the late 1980s; one of only two DOCa regions.",
          wines: [
            w("Priorat", "red", ["grenache", "carignan"], "DOQ / DOCa · old vines on slate", [5, 4, 4, 1],
              "kirsch, blackberry, licorice, crushed slate, herbs", "Dense and mineral, from tiny yields of old vines.", "Grilled lamb, beef stew, romesco", { age: "5-20 years" }),
          ],
        },
        {
          slug: "rias-baixas", name: "Rías Baixas", lat: 42.4, lon: -8.7, climate: "Cool, wet Atlantic",
          blurb: "Green, rainy Galicia, where vines are trained high on pergolas to escape damp and rot.",
          wines: [
            w("Albariño", "white", ["albarino"], "DO", [2, 5, 1, 1],
              "peach, lemon, apricot, sea salt", "Fresh and aromatic, with a briny finish that suits the local seafood.", "Octopus (pulpo a la gallega), shellfish, ceviche"),
          ],
        },
        {
          slug: "penedes", name: "Penedès (Cava)", lat: 41.35, lon: 1.7, climate: "Mediterranean",
          blurb: "Southwest of Barcelona, the heart of Cava production, made by the same bottle-fermentation method as Champagne.",
          wines: [
            w("Cava Brut", "sparkling", ["viura", "xarel-lo", "parellada"], "DO · traditional method, at least 9 months on lees", [2, 4, 1, 1],
              "lemon, green apple, almond, earth", "Crisp, earthy and great value; Xarel·lo adds body.", "Tapas, jamón, fried calamari"),
          ],
        },
        {
          slug: "jerez", name: "Jerez (Sherry)", lat: 36.7, lon: -6.1, climate: "Hot, Atlantic breezes",
          blurb: "Brilliant white albariza chalk soils near Cádiz. Wines age in a solera, a stack of barrels blending young and old wine, sometimes under a layer of yeast called flor.",
          wines: [
            w("Fino", "fortified", ["palomino"], "DO · aged under flor", [2, 4, 1, 1],
              "almond, bread dough, sea salt, green apple", "Bone-dry, pale and tangy; the flor shields it from air. Serve chilled.", "Olives, almonds, jamón, fried fish"),
            w("Amontillado", "fortified", ["palomino"], "DO · first under flor, then oxidatively", [3, 4, 1, 1],
              "hazelnut, toffee, orange peel, salt", "Begins as Fino, then the flor dies and the wine ages in air: amber, nutty, dry.", "Consommé, mushrooms, aged cheese"),
            w("Oloroso", "fortified", ["palomino"], "DO · aged oxidatively, no flor", [4, 3, 1, 1],
              "walnut, leather, dried fig, spice", "Dark, rich and (despite appearances) dry.", "Stews, game, oxtail"),
            w("Pedro Ximénez", "sweet", ["pedro-ximenez"], "DO · sun-dried grapes", [5, 2, 1, 5],
              "fig, raisin, molasses, coffee, licorice", "Near-black and syrupy: one of the sweetest wines in the world.", "Poured over vanilla ice cream, blue cheese"),
          ],
        },
        {
          slug: "rueda", name: "Rueda", lat: 41.4, lon: -4.95, climate: "High-altitude continental",
          blurb: "A plateau in Castilla y León devoted to crisp white Verdejo, often harvested at night to keep it fresh.",
          wines: [
            w("Rueda Verdejo", "white", ["verdejo"], "DO", [2, 4, 1, 1],
              "lime, fennel, grass, bitter almond", "Zesty and herbal with a gently bitter finish.", "Tapas, salads, white fish"),
          ],
        },
      ],
    },
    {
      id: "620", slug: "portugal", name: "Portugal",
      blurb: "A treasure trove of native grapes (over 250) and the home of Port and Madeira. The Douro was one of the world's first demarcated wine regions, in 1756.",
      regions: [
        {
          slug: "douro", name: "Douro Valley", lat: 41.15, lon: -7.6, climate: "Hot continental",
          blurb: "Dramatic schist terraces along the Douro river. Port is fortified here and traditionally aged downriver in Vila Nova de Gaia.",
          wines: [
            w("Vintage Port", "fortified", ["touriga-nacional", "touriga-franca"], "DOC · declared only in the best years", [5, 3, 5, 5],
              "blackberry, violet, chocolate, licorice", "Fortified mid-fermentation to stay sweet; bottled after 2 years and aged for decades.", "Stilton, dark chocolate, walnuts", { age: "20-50+ years" }),
            w("Tawny Port (10/20 Year)", "fortified", ["touriga-nacional", "touriga-franca"], "DOC · aged in small barrels", [4, 3, 2, 5],
              "caramel, toasted nuts, dried fig, orange peel", "Long barrel aging turns it amber-brown, nutty and mellow. Serve lightly chilled.", "Crème brûlée, pecan pie, aged cheese"),
            w("Douro Tinto", "red", ["touriga-nacional", "touriga-franca"], "DOC · dry red", [5, 3, 4, 1],
              "blackberry, violet, rockrose, schist", "The same grapes as Port, made dry: dark, floral and structured.", "Roast meats, bacalhau (salt cod)", { age: "5-15 years" }),
          ],
        },
        {
          slug: "vinho-verde", name: "Vinho Verde", lat: 41.7, lon: -8.4, climate: "Cool, rainy Atlantic",
          blurb: "Portugal's green northwest. 'Green wine' means young, not green in color.",
          wines: [
            w("Vinho Verde", "white", ["loureiro", "albarino"], "DOC · often with a slight spritz", [1, 5, 1, 1],
              "lime, green apple, white flowers", "Light, low-alcohol and zesty, often with a gentle prickle.", "Grilled sardines, salads, sushi"),
            w("Alvarinho (Monção e Melgaço)", "white", ["albarino"], "DOC sub-region", [3, 5, 1, 1],
              "peach, lemon, saline", "Fuller and more serious: the same grape as Spain's Albariño, across the river.", "Seafood rice, grilled fish"),
          ],
        },
        {
          slug: "madeira", name: "Madeira", lat: 32.75, lon: -16.95, climate: "Subtropical island",
          blurb: "An Atlantic island whose wines are heated and deliberately oxidized, a method born when barrels crossed the tropics in ship holds. Practically indestructible once opened.",
          wines: [
            w("Madeira (Sercial to Malmsey)", "fortified", ["sercial", "malvasia", "tinta-negra"], "DOC · styles from dry Sercial to sweet Malmsey", [4, 5, 1, 3],
              "caramel, walnut, orange marmalade, coffee, smoke", "Searing acidity balances the sweetness; vintage Madeiras can last over 100 years.", "Dry: consommé, nuts. Sweet: chocolate, toffee desserts", { age: "Over a century" }),
          ],
        },
        {
          slug: "alentejo", name: "Alentejo", lat: 38.55, lon: -7.9, climate: "Hot, dry",
          blurb: "Rolling southern plains of cork oak and olive groves, making ripe, generous reds. Some producers still ferment in clay amphorae (talha).",
          wines: [
            w("Alentejo Tinto", "red", ["tempranillo", "trincadeira", "alicante-bouschet"], "DOC", [4, 3, 3, 1],
              "black cherry, plum, cocoa, spice", "Ripe, soft and plush; excellent value.", "Black pork (porco preto), grilled meats"),
          ],
        },
        {
          slug: "dao", name: "Dão", lat: 40.55, lon: -7.9, climate: "Continental, mountain-sheltered",
          blurb: "Granite highlands ringed by mountains; the birthplace of Touriga Nacional. Elegant rather than powerful.",
          wines: [
            w("Dão Tinto", "red", ["touriga-nacional"], "DOC", [3, 4, 3, 1],
              "red cherry, violet, pine, spice", "Fresh, floral and mid-weight: Portugal's Burgundy.", "Roast kid goat, mushroom dishes"),
            w("Dão Encruzado", "white", ["encruzado"], "DOC", [3, 4, 1, 1],
              "citrus, pear, resin, toast", "Textured, mineral and age-worthy.", "Roast chicken, cod"),
          ],
        },
      ],
    },
    {
      id: "276", slug: "germany", name: "Germany",
      blurb: "Among the world's most northerly major wine countries; Riesling is king. Prädikat levels (Kabinett, Spätlese, Auslese…) measure grape ripeness at harvest, not sweetness in the glass.",
      regions: [
        {
          slug: "mosel", name: "Mosel", lat: 49.95, lon: 6.95, climate: "Cool continental",
          blurb: "Vertiginous slate slopes above a winding river: some of the steepest vineyards on earth. Light, low-alcohol Riesling of unmatched delicacy.",
          wines: [
            w("Mosel Riesling Kabinett", "white", ["riesling"], "Prädikatswein · lightest ripeness level", [1, 5, 1, 2],
              "green apple, lime, white peach, slate", "Feather-light (often around 8% alcohol), with racy acid balancing a touch of sweetness.", "Thai food, smoked trout, pork", { age: "3-20 years" }),
            w("Mosel Riesling Auslese", "sweet", ["riesling"], "Prädikatswein · selected very ripe bunches", [3, 5, 1, 4],
              "apricot, honey, pineapple, slate", "Lusciously sweet yet electric with acidity; can age for decades.", "Blue cheese, fruit desserts, foie gras", { age: "10-40 years" }),
            w("Eiswein", "sweet", ["riesling"], "Prädikatswein · grapes picked frozen on the vine", [4, 5, 1, 5],
              "pineapple, lime, honey, candied citrus", "Pressed frozen, so only drops of concentrated juice flow: intense sweetness and acid.", "Fruit tarts, or on its own as dessert"),
          ],
        },
        {
          slug: "rheingau", name: "Rheingau", lat: 50.0, lon: 8.0, climate: "Cool continental",
          blurb: "A south-facing stretch where the Rhine flows west, historically the source of Germany's most prestigious Rieslings. Schloss Johannisberg is credited with discovering late harvest wine (Spätlese) in 1775.",
          wines: [
            w("Rheingau Riesling Trocken (GG)", "white", ["riesling"], "Grosses Gewächs · dry, top vineyard", [3, 5, 1, 1],
              "peach, lime, smoke, slate", "Dry, fuller-bodied and structured Riesling from classified sites.", "Roast pork, sushi, white asparagus", { age: "5-25 years" }),
          ],
        },
        {
          slug: "pfalz", name: "Pfalz", lat: 49.3, lon: 8.15, climate: "Warm, dry (for Germany)",
          blurb: "Sheltered by the Haardt mountains, one of Germany's warmest regions: riper Riesling and excellent Pinot Noir (Spätburgunder).",
          wines: [
            w("Pfalz Spätburgunder", "red", ["pinot-noir"], "Qualitätswein · Germany's Pinot Noir", [3, 4, 2, 1],
              "red cherry, raspberry, smoke, earth", "Germany is the world's third-largest grower of Pinot Noir; Pfalz versions are pure and elegant.", "Duck, venison, mushrooms"),
          ],
        },
        {
          slug: "franken", name: "Franken", lat: 49.8, lon: 10.0, climate: "Continental",
          blurb: "Bavaria's wine region along the Main river, recognizable by its flat, round Bocksbeutel bottle.",
          wines: [
            w("Franken Silvaner", "white", ["silvaner"], "Qualitätswein · Bocksbeutel bottle", [3, 3, 1, 1],
              "green apple, herbs, earth, stone", "Dry, earthy and understated: Silvaner's best expression.", "White asparagus, freshwater fish, sausages"),
          ],
        },
      ],
    },
    {
      id: "040", slug: "austria", name: "Austria",
      blurb: "Small but precise, with a focus on dry whites. Grüner Veltliner covers about a third of the vineyards.",
      regions: [
        {
          slug: "wachau", name: "Wachau", lat: 48.37, lon: 15.42, climate: "Continental, cool nights",
          blurb: "Stone-walled terraces above the Danube, a UNESCO World Heritage landscape. Its own classification runs Steinfeder, Federspiel, Smaragd (ripest).",
          wines: [
            w("Grüner Veltliner Smaragd", "white", ["gruner-veltliner"], "Wachau · Smaragd (ripest category)", [4, 4, 1, 1],
              "white pepper, green apple, lentil, citrus", "Full and spicy, with Grüner's peppery snap.", "Wiener schnitzel, asparagus, Thai food", { age: "3-15 years" }),
            w("Wachau Riesling", "white", ["riesling"], "Federspiel / Smaragd", [3, 5, 1, 1],
              "apricot, lime, stone", "Dry, apricot-scented and steely from primary rock soils.", "Trout, pork, Asian dishes"),
          ],
        },
        {
          slug: "burgenland", name: "Burgenland", lat: 47.75, lon: 16.75, climate: "Warm, Pannonian",
          blurb: "Austria's warm east, around the shallow Neusiedlersee lake, whose autumn mists encourage noble rot.",
          wines: [
            w("Blaufränkisch (Mittelburgenland)", "red", ["blaufrankisch"], "DAC", [4, 4, 3, 1],
              "blackberry, sour cherry, black pepper, minerals", "Structured, peppery and fresh: Austria's finest red.", "Goulash, roast duck, game"),
            w("Ruster Ausbruch", "sweet", ["furmint", "welschriesling"], "Rust · botrytized; historic style, often a blend", [4, 4, 1, 5],
              "apricot, honey, saffron, orange peel", "A sweet, noble-rot wine with a history as long as Tokaji's.", "Blue cheese, apricot desserts"),
          ],
        },
        {
          slug: "vienna", name: "Vienna", lat: 48.25, lon: 16.35, climate: "Continental",
          blurb: "The only world capital with significant vineyards inside the city. Wine is poured young in rustic Heurigen taverns.",
          wines: [
            w("Wiener Gemischter Satz", "white", ["gruner-veltliner", "riesling", "pinot-blanc"], "DAC · field blend", [2, 4, 1, 1],
              "apple, citrus, white flowers, herbs", "Several grapes grown, picked and fermented together: fresh and fragrant.", "Heuriger buffet, schnitzel, salads"),
          ],
        },
      ],
    },
    {
      id: "348", slug: "hungary", name: "Hungary",
      blurb: "Tokaj was classified in 1730, among the world's first vineyard classifications, and its sweet wines graced royal courts across Europe.",
      regions: [
        {
          slug: "tokaj", name: "Tokaj", lat: 48.12, lon: 21.4, climate: "Continental, misty autumns",
          blurb: "Volcanic hills at the meeting of two rivers, whose autumn mists bring noble rot.",
          wines: [
            w("Tokaji Aszú", "sweet", ["furmint"], "Botrytized; at least 5 puttonyos (120 g/L sugar)", [4, 5, 1, 5],
              "apricot, orange marmalade, honey, saffron, tea", "Shriveled aszú berries soaked in base wine: sweet, intensely acidic and nearly immortal.", "Foie gras, blue cheese, fruit desserts", { age: "Decades to centuries" }),
            w("Tokaj Dry Furmint", "white", ["furmint"], "Dry", [3, 5, 1, 1],
              "pear, quince, smoke, lime", "Racy and smoky, showing Furmint's volcanic minerality.", "Pork, chicken paprikash, river fish"),
          ],
        },
        {
          slug: "eger", name: "Eger", lat: 47.9, lon: 20.4, climate: "Continental",
          blurb: "A northern hill region and historic town famous for its red blend, 'Bull's Blood'.",
          wines: [
            w("Egri Bikavér (Bull's Blood)", "red", ["blaufrankisch", "kadarka", "merlot"], "PDO · blend of at least 4 grapes", [3, 4, 3, 1],
              "sour cherry, blackberry, paprika, spice", "Legend says defenders drank red wine during the 1552 siege of Eger, and the Turks believed it was bull's blood.", "Goulash, roast pork, stuffed peppers"),
          ],
        },
      ],
    },
    {
      id: "300", slug: "greece", name: "Greece",
      blurb: "Winemaking reaches back thousands of years, and many native grapes are found nowhere else.",
      regions: [
        {
          slug: "santorini", name: "Santorini", lat: 36.4, lon: 25.45, climate: "Hot, dry, windy island",
          blurb: "Volcanic ash and pumice soils. Vines are woven into ground-hugging baskets (kouloura) to shelter grapes from the wind. The phylloxera louse never reached here, so many vines are ungrafted and centuries old.",
          wines: [
            w("Santorini Assyrtiko", "white", ["assyrtiko"], "PDO", [3, 5, 1, 1],
              "lemon, saline, flint, smoke", "Bone-dry, electric and salty, with acidity that survives fierce heat.", "Grilled octopus, fish, feta", { age: "2-15 years" }),
            w("Vinsanto", "sweet", ["assyrtiko"], "PDO · sun-dried grapes, long barrel aging", [5, 4, 1, 5],
              "raisin, fig, coffee, caramel, citrus peel", "Sweet, dark and tangy, made from grapes dried in the sun.", "Baklava, nuts, dark chocolate"),
          ],
        },
        {
          slug: "naoussa", name: "Naoussa", lat: 40.63, lon: 22.07, climate: "Continental",
          blurb: "Mountain slopes in Macedonia; home of Xinomavro.",
          wines: [
            w("Naoussa Xinomavro", "red", ["xinomavro"], "PDO", [3, 5, 5, 1],
              "tomato, olive, red fruit, dried herbs", "High acid, firm tannin and savory: often compared to Barolo.", "Moussaka, lamb, tomato-based dishes", { age: "8-25 years" }),
          ],
        },
        {
          slug: "nemea", name: "Nemea", lat: 37.8, lon: 22.66, climate: "Mediterranean",
          blurb: "In the Peloponnese, Greece's largest red-wine region, devoted to Agiorgitiko (St. George).",
          wines: [
            w("Nemea Agiorgitiko", "red", ["agiorgitiko"], "PDO", [3, 3, 3, 1],
              "red cherry, plum, nutmeg, sweet spice", "Soft, velvety and easy to love.", "Souvlaki, pastitsio, tomato stews"),
          ],
        },
      ],
    },
    {
      id: "268", slug: "georgia", name: "Georgia",
      blurb: "Often called the cradle of wine: grape residue in clay jars dates back about 8,000 years. Traditional qvevri winemaking is on UNESCO's intangible heritage list.",
      regions: [
        {
          slug: "kakheti", name: "Kakheti", lat: 41.9, lon: 45.8, climate: "Continental",
          blurb: "Georgia's main wine region, in the east beneath the Caucasus. Wines ferment and age in buried clay qvevri.",
          wines: [
            w("Rkatsiteli (qvevri amber)", "orange", ["rkatsiteli"], "Traditional · months on skins in buried clay qvevri", [4, 4, 4, 1],
              "dried apricot, walnut, quince, black tea, honey", "Amber, grippy and savory: the original orange wine.", "Khachapuri, walnut dishes, roast pork"),
            w("Saperavi", "red", ["saperavi"], "Kakheti", [5, 4, 4, 1],
              "blackberry, black cherry, licorice, spice", "Inky, red-fleshed grape: dark and fresh.", "Grilled meats (mtsvadi), lamb stew"),
          ],
        },
      ],
    },
    {
      id: "756", slug: "switzerland", name: "Switzerland",
      blurb: "Spectacular mountain vineyards, and the Swiss drink most of what they make: only about 1-2% is exported.",
      regions: [
        {
          slug: "valais-vaud", name: "Valais & Vaud", lat: 46.3, lon: 7.2, climate: "Alpine, sunny and dry",
          blurb: "The Rhône's upper valley (Valais) and the terraces of Lavaux above Lake Geneva (Vaud, a UNESCO site).",
          wines: [
            w("Chasselas (Fendant / Lavaux)", "white", ["chasselas"], "AOC", [2, 2, 1, 1],
              "linden, pear, almond, minerals", "Delicate, gentle and low in acid: a transparent window onto its site.", "Raclette, fondue, lake fish"),
            w("Petite Arvine", "white", ["petite-arvine"], "Valais AOC", [3, 5, 1, 1],
              "grapefruit, rhubarb, wisteria, saline", "Zesty alpine white with a salty finish.", "Fish, Asian dishes, mountain cheeses"),
          ],
        },
      ],
    },
    {
      id: "826", slug: "united-kingdom", name: "United Kingdom",
      blurb: "Warming summers and chalk soils like Champagne's have made southern England a serious sparkling-wine producer.",
      regions: [
        {
          slug: "southern-england", name: "Sussex & Kent", lat: 50.95, lon: 0.2, climate: "Cool maritime",
          blurb: "The same chalk seam that runs under Champagne surfaces in the South Downs.",
          wines: [
            w("English Sparkling Wine", "sparkling", ["chardonnay", "pinot-noir", "pinot-meunier"], "Traditional method · Sussex PDO", [2, 5, 1, 1],
              "green apple, lemon, brioche, hedgerow flowers", "Racy, high-acid and fine-boned, made just like Champagne.", "Fish and chips, smoked salmon, oysters"),
          ],
        },
      ],
    },
  );
})();
