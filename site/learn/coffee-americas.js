/* Coffee Atlas: the Americas. Same format as coffee-africa.js. */
(function () {
  const C = window.COFFEE_ATLAS, c = C.c;
  C.countries.push(
    {
      id: "170", slug: "colombia", name: "Colombia",
      blurb: "The world's largest grower of washed Arabica. Over half a million small farms sit in the Andes, and the country's position near the equator gives two harvests a year in many regions (a main crop and a smaller 'mitaca').",
      regions: [
        {
          slug: "huila", name: "Huila", lat: 2.2, lon: -75.6, altitude: "1,500–2,000 m", harvest: "Apr–Jun and Oct–Dec",
          blurb: "Colombia's largest producing department, in the south where the Andes split. Known for sweet, fruity coffees and newer varieties like Pink Bourbon.",
          coffees: [
            c("Huila Washed", "washed", ["caturra", "castillo"], ["light", "medium"], [3, 4, 4],
              "red fruit, panela, orange, caramel", "Sweet and juicy with cane sugar ('panela') and red fruit; very balanced.",
              "Orange, red berries and panela | Caramel, red apple and cocoa | Chocolate and toast",
              ["drip", "aeropress", "pourover"]),
          ],
        },
        {
          slug: "narino", name: "Nariño", lat: 1.3, lon: -77.3, altitude: "1,800–2,300 m", harvest: "Apr–Jul",
          blurb: "Near the Ecuador border, some of the highest coffee farms anywhere; warm air from deep canyons lets coffee grow this high near the equator.",
          coffees: [
            c("Nariño Supremo", "washed", ["caturra", "castillo", "typica"], ["light"], [3, 5, 4],
              "lime, red apple, honey, floral", "Crisp and sparkling, with citrus and floral notes from extreme altitude.",
              "Lime, green apple and florals | Red apple and honey | Caramel with lemon peel",
              ["pourover", "aeropress"], { note: "'Supremo' and 'Excelso' are bean-size grades, not quality scores." }),
          ],
        },
        {
          slug: "cauca", name: "Cauca", lat: 2.45, lon: -76.6, altitude: "1,700–2,100 m", harvest: "Apr–Jun",
          blurb: "Plateau around Popayán with volcanic soil and steady temperatures; consistent, sweet coffees.",
          coffees: [
            c("Cauca Excelso", "washed", ["castillo", "caturra"], ["medium"], [3, 4, 4],
              "caramel, red apple, milk chocolate, citrus", "Clean, sweet and rounded with a gentle fruit edge.",
              "Citrus and red apple | Caramel, apple and milk chocolate | Dark caramel and cocoa",
              ["drip", "aeropress", "espresso"]),
          ],
        },
        {
          slug: "antioquia", name: "Antioquia", lat: 6.2, lon: -75.6, altitude: "1,300–2,000 m", harvest: "Sep–Dec",
          blurb: "The hills around Medellín, heart of Colombia's traditional coffee culture and the classic 'Colombian' cup.",
          coffees: [
            c("Antioquia Excelso", "washed", ["castillo", "caturra"], ["medium", "dark"], [4, 3, 4],
              "milk chocolate, nut, caramel, citrus", "The familiar, comforting Colombian cup: nutty, chocolatey and smooth.",
              "Citrus and nut, a bit thin | Milk chocolate, caramel and nut | Dark chocolate and toasted nut",
              ["espresso", "coldbrew", "drip"]),
          ],
        },
      ],
    },
    {
      id: "076", slug: "brazil", name: "Brazil",
      blurb: "The world's largest producer by far, about a third of all coffee. Farms are often big, flat and machine-harvested at modest altitude, and most coffee is dried natural or pulped natural: nutty, chocolatey and low in acidity.",
      regions: [
        {
          slug: "sul-de-minas", name: "Sul de Minas", lat: -21.8, lon: -45.4, altitude: "900–1,300 m", harvest: "May–Sep",
          blurb: "Rolling hills in southern Minas Gerais, Brazil's single largest coffee area and a staple of espresso blends worldwide.",
          coffees: [
            c("Sul de Minas Natural", "natural", ["mundo-novo", "yellow-bourbon", "catuai"], ["medium", "dark"], [4, 2, 4],
              "peanut, milk chocolate, caramel, dried fruit", "Smooth, nutty and chocolatey with very gentle acidity.",
              "Peanut and dried fruit, a bit flat | Milk chocolate, caramel and peanut | Dark chocolate, thick and sweet",
              ["espresso", "moka", "ibrik", "frenchpress"]),
          ],
        },
        {
          slug: "cerrado-mineiro", name: "Cerrado Mineiro", lat: -18.9, lon: -46.9, altitude: "800–1,300 m", harvest: "May–Sep",
          blurb: "A flat savanna plateau with a clear wet and dry season, ideal for drying coffee on patios; Brazil's first coffee region with a protected origin (2005), upgraded to a full designation of origin in 2013.",
          coffees: [
            c("Cerrado Mineiro Pulped Natural", "honey", ["catuai", "mundo-novo"], ["medium"], [4, 2, 4],
              "hazelnut, cocoa, brown sugar, orange", "Round and sweet: hazelnut and cocoa with a hint of orange.",
              "Orange and nut, light | Hazelnut, cocoa and brown sugar | Bittersweet cocoa",
              ["frenchpress", "espresso", "coldbrew"]),
          ],
        },
        {
          slug: "mogiana", name: "Mogiana", lat: -21.4, lon: -47.3, altitude: "900–1,200 m", harvest: "May–Sep",
          blurb: "Historic region on the São Paulo–Minas border with old Bourbon plantings and sweet, full coffees.",
          coffees: [
            c("Mogiana Yellow Bourbon", "natural", ["yellow-bourbon"], ["medium"], [4, 3, 5],
              "caramel, almond, cocoa, orange peel", "Very sweet and smooth, like caramel and almonds.",
              "Orange peel and almond | Caramel, almond and cocoa | Cocoa and toffee",
              ["coldbrew", "espresso", "frenchpress"]),
          ],
        },
      ],
    },
    {
      id: "320", slug: "guatemala", name: "Guatemala",
      blurb: "Volcanoes, high valleys and distinct microclimates across eight official coffee regions. Classic Guatemalan coffee is full-bodied with cocoa, spice and a bright edge.",
      regions: [
        {
          slug: "antigua", name: "Antigua", lat: 14.56, lon: -90.73, altitude: "1,500–1,700 m", harvest: "Jan–Mar",
          blurb: "A valley ringed by three volcanoes; fresh volcanic ash enriches the soil, and shade trees protect from frost.",
          coffees: [
            c("Antigua Washed", "washed", ["bourbon", "caturra"], ["medium"], [4, 3, 4],
              "cocoa, spice, orange, toffee", "Rich and chocolatey with a hint of spice and a clean orange brightness.",
              "Orange and spice, lively | Cocoa, toffee and spice | Dark cocoa and smoke",
              ["espresso", "frenchpress", "drip"]),
          ],
        },
        {
          slug: "huehuetenango", name: "Huehuetenango", lat: 15.5, lon: -91.6, altitude: "1,500–2,000 m", harvest: "Jan–Apr",
          blurb: "Remote, high and dry highlands near Mexico; warm winds from the Tehuantepec plain keep frost away so coffee grows very high.",
          coffees: [
            c("Huehuetenango Washed", "washed", ["bourbon", "caturra", "catuai"], ["light", "medium"], [3, 4, 4],
              "stone fruit, red wine, cane sugar, floral", "Fruity and winey with a crisp finish; Guatemala's most complex coffees.",
              "Peach, florals and winey acidity | Stone fruit and cane sugar | Caramel and cocoa",
              ["aeropress", "pourover", "drip"]),
          ],
        },
        {
          slug: "atitlan", name: "Atitlán", lat: 14.68, lon: -91.2, altitude: "1,500–1,800 m", harvest: "Dec–Mar",
          blurb: "Slopes around volcanic Lake Atitlán; the lake's daily breezes shape the climate.",
          coffees: [
            c("Atitlán Washed", "washed", ["bourbon", "typica", "caturra"], ["medium"], [4, 3, 4],
              "chocolate, citrus, floral, nut", "Full and chocolatey with a floral lift.",
              "Citrus and florals | Chocolate, nut and citrus | Dark chocolate",
              ["frenchpress", "drip"]),
          ],
        },
      ],
    },
    {
      id: "188", slug: "costa-rica", name: "Costa Rica",
      blurb: "Grows almost only Arabica: Robusta planting was banned in 1988 to protect quality, and although a 2018 decree allowed it in low zones, the country remains essentially all-Arabica. Small 'micro-mills' let farmers process their own coffee, and Costa Rica popularized the honey process.",
      regions: [
        {
          slug: "tarrazu", name: "Tarrazú", lat: 9.65, lon: -84.02, altitude: "1,200–1,900 m", harvest: "Nov–Mar",
          blurb: "The best-known region, in the Los Santos valleys south of San José; dense beans from cool, high slopes.",
          coffees: [
            c("Tarrazú Washed", "washed", ["caturra", "catuai"], ["light", "medium"], [3, 5, 4],
              "citrus, honey, cocoa, red apple", "Clean, bright and sweet, the classic Central American profile.",
              "Lemon, orange and honey | Red apple, honey and cocoa | Cocoa and caramel",
              ["pourover", "drip", "aeropress"]),
          ],
        },
        {
          slug: "west-valley", name: "West Valley", lat: 10.05, lon: -84.38, altitude: "1,200–1,700 m", harvest: "Nov–Feb",
          blurb: "Home of the Villa Sarchí variety and many experimental micro-mills.",
          coffees: [
            c("West Valley Honey", "honey", ["villa-sarchi", "caturra"], ["light"], [3, 4, 5],
              "apricot, honey, raisin, brown sugar", "Syrupy sweet with stone fruit; the sticky fruit layer left on during drying shows.",
              "Apricot and honey | Raisin, brown sugar and caramel | Molasses and toast",
              ["pourover", "aeropress", "drip"]),
          ],
        },
      ],
    },
    {
      id: "591", slug: "panama", name: "Panama",
      blurb: "Small in volume but famous for Geisha, which Hacienda La Esmeralda revealed at a 2004 competition. Its floral, tea-like Geishas set world auction records every year.",
      regions: [
        {
          slug: "boquete", name: "Boquete", lat: 8.78, lon: -82.43, altitude: "1,400–2,000 m", harvest: "Dec–Mar",
          blurb: "Cloud-forest valley on the slopes of Volcán Barú, where misty 'bajareque' drizzle and cool nights slow ripening.",
          coffees: [
            c("Panama Geisha Washed", "washed", ["geisha"], ["light"], [2, 4, 5],
              "jasmine, bergamot, peach, papaya, honey", "Perfumed and silky, more like fine tea than coffee.",
              "Jasmine, bergamot and peach: the reason to buy it | Honey and stone fruit, florals fade | Wasted: florals gone, only toast",
              ["pourover", "aeropress"], { note: "Among the most expensive coffees sold; only roast it light." }),
            c("Boquete Catuaí Natural", "natural", ["catuai"], ["medium"], [3, 3, 5],
              "strawberry, chocolate, caramel", "Sweet and fruity everyday Panama.",
              "Strawberry, bright | Strawberry and chocolate | Chocolate and caramel",
              ["aeropress", "drip", "espresso"]),
          ],
        },
        {
          slug: "volcan", name: "Volcán", lat: 8.77, lon: -82.63, altitude: "1,300–1,900 m", harvest: "Dec–Mar",
          blurb: "The drier western side of Volcán Barú, increasingly known for natural and experimental Geishas.",
          coffees: [
            c("Volcán Geisha Natural", "natural", ["geisha"], ["light"], [3, 4, 5],
              "tropical fruit, strawberry, rose, honey", "Florals plus ripe tropical fruit from drying in the cherry.",
              "Rose, mango and strawberry | Honeyed fruit | Not recommended",
              ["pourover", "aeropress"]),
          ],
        },
      ],
    },
    {
      id: "340", slug: "honduras", name: "Honduras",
      blurb: "Central America's largest producer. Quality has risen fast thanks to its national coffee institute (IHCAFE) and regional origins like Marcala.",
      regions: [
        {
          slug: "marcala", name: "Marcala", lat: 14.15, lon: -88.03, altitude: "1,300–1,700 m", harvest: "Dec–Mar",
          blurb: "Southwestern highlands near El Salvador; Honduras's first protected coffee origin (2005).",
          coffees: [
            c("Marcala Washed", "washed", ["catuai", "lempira", "bourbon"], ["medium"], [3, 3, 4],
              "caramel, apple, milk chocolate, citrus", "Sweet, mellow and dependable: great value.",
              "Green apple and citrus | Caramel, apple and milk chocolate | Cocoa and toast",
              ["drip", "aeropress", "coldbrew"]),
          ],
        },
        {
          slug: "copan", name: "Copán", lat: 14.85, lon: -89.0, altitude: "1,000–1,500 m", harvest: "Nov–Mar",
          blurb: "Western region near the Maya ruins of Copán and the Guatemalan border.",
          coffees: [
            c("Copán Washed", "washed", ["bourbon", "catuai"], ["medium", "dark"], [4, 3, 4],
              "chocolate, toffee, red apple", "Round and chocolatey with toffee sweetness.",
              "Red apple, light | Toffee and chocolate | Dark chocolate and molasses",
              ["moka", "espresso", "frenchpress"]),
          ],
        },
      ],
    },
    {
      id: "222", slug: "el-salvador", name: "El Salvador",
      blurb: "Kept much of its old Bourbon while neighbors replanted, and gave the world the Pacas and Pacamara varieties.",
      regions: [
        {
          slug: "santa-ana", name: "Santa Ana", lat: 13.9, lon: -89.7, altitude: "1,200–2,000 m", harvest: "Nov–Mar",
          blurb: "The Apaneca-Ilamatepec range of volcanoes in the west, home to most of the country's specialty farms.",
          coffees: [
            c("Santa Ana Bourbon Honey", "honey", ["bourbon"], ["medium"], [3, 3, 5],
              "honey, caramel, milk chocolate, red apple", "Very sweet and smooth with gentle fruit.",
              "Red apple and honey | Caramel, honey and milk chocolate | Caramel and toast",
              ["drip", "aeropress", "espresso"]),
            c("Pacamara Washed", "washed", ["pacamara"], ["light"], [3, 4, 4],
              "grapefruit, chocolate, herbal, tropical fruit", "Bold and unusual: big beans with citrus, savory herbs and chocolate.",
              "Grapefruit, tropical fruit, herbal | Chocolate and citrus | Savory, dark chocolate",
              ["pourover", "aeropress"]),
          ],
        },
      ],
    },
    {
      id: "558", slug: "nicaragua", name: "Nicaragua",
      blurb: "Coffee grows in the northern mountains, much of it shade-grown by cooperatives; sweet, mild and balanced.",
      regions: [
        {
          slug: "jinotega", name: "Jinotega", lat: 13.1, lon: -86.0, altitude: "1,100–1,700 m", harvest: "Dec–Mar",
          blurb: "Nicaragua's biggest coffee department, misty highlands called the 'city of mists'.",
          coffees: [
            c("Jinotega Washed", "washed", ["caturra", "bourbon"], ["medium"], [3, 3, 4],
              "milk chocolate, almond, citrus", "Mild, sweet and nutty.",
              "Citrus and almond | Milk chocolate and almond | Dark chocolate",
              ["drip", "coldbrew", "frenchpress"]),
          ],
        },
        {
          slug: "nueva-segovia", name: "Nueva Segovia", lat: 13.75, lon: -86.3, altitude: "1,200–1,800 m", harvest: "Jan–Apr",
          blurb: "The highest region, on the Honduran border; recent competition winners come from here.",
          coffees: [
            c("Nueva Segovia Washed", "washed", ["caturra", "pacamara"], ["light", "medium"], [3, 4, 4],
              "citrus, caramel, floral, stone fruit", "Brighter and more floral than most Nicaraguan coffee.",
              "Citrus and florals | Caramel and stone fruit | Caramel and cocoa",
              ["pourover", "aeropress"]),
          ],
        },
      ],
    },
    {
      id: "484", slug: "mexico", name: "Mexico",
      blurb: "One of the world's biggest organic coffee producers; most is grown by indigenous smallholders in the south. Typically light-bodied, nutty and chocolatey.",
      regions: [
        {
          slug: "chiapas", name: "Chiapas", lat: 15.4, lon: -92.4, altitude: "1,000–1,700 m", harvest: "Dec–Mar",
          blurb: "Mexico's top coffee state, in the Sierra Madre near Guatemala; lots of organic and cooperative coffee.",
          coffees: [
            c("Chiapas Washed", "washed", ["typica", "bourbon"], ["medium", "dark"], [3, 3, 4],
              "chocolate, nut, light citrus", "Smooth, soft and chocolatey with little bite.",
              "Light citrus and nut, thin | Chocolate and nut | Dark chocolate, smooth",
              ["moka", "coldbrew", "drip"]),
          ],
        },
        {
          slug: "oaxaca", name: "Oaxaca", lat: 15.95, lon: -96.45, altitude: "900–1,700 m", harvest: "Dec–Mar",
          blurb: "Southern mountains above the Pacific; Pluma Hidalgo gave its name to a local Typica.",
          coffees: [
            c("Oaxaca Pluma", "washed", ["typica"], ["medium"], [3, 3, 4],
              "chocolate, orange, almond", "Delicate and sweet, with orange and almond.",
              "Orange and almond | Chocolate and orange | Cocoa and toast",
              ["drip", "pourover"]),
          ],
        },
        {
          slug: "veracruz", name: "Veracruz", lat: 19.4, lon: -96.95, altitude: "900–1,400 m", harvest: "Nov–Mar",
          blurb: "Coatepec near Xalapa, Mexico's oldest coffee region, on the Gulf side.",
          coffees: [
            c("Veracruz Altura Coatepec", "washed", ["typica", "bourbon"], ["medium"], [3, 3, 4],
              "milk chocolate, nut, soft citrus", "Light, nutty and easy-drinking.",
              "Soft citrus | Milk chocolate and nut | Cocoa",
              ["drip", "frenchpress"], { note: "'Altura' means high-grown." }),
          ],
        },
      ],
    },
    {
      id: "604", slug: "peru", name: "Peru",
      blurb: "A leading source of organic and Fair Trade coffee, grown by smallholders on the eastern Andes slopes.",
      regions: [
        {
          slug: "cajamarca", name: "Cajamarca", lat: -5.7, lon: -78.8, altitude: "1,200–2,000 m", harvest: "May–Sep",
          blurb: "The northern provinces around Jaén and San Ignacio, Peru's largest coffee zone.",
          coffees: [
            c("Cajamarca Washed", "washed", ["typica", "bourbon", "caturra"], ["medium"], [3, 3, 4],
              "milk chocolate, caramel, red apple", "Gentle, sweet and clean.",
              "Red apple and citrus | Caramel and milk chocolate | Cocoa and toast",
              ["drip", "aeropress", "coldbrew"]),
          ],
        },
      ],
    },
    {
      id: "068", slug: "bolivia", name: "Bolivia",
      blurb: "Tiny production but some extremely high farms in the Yungas valleys; rare and prized when found.",
      regions: [
        {
          slug: "caranavi", name: "Caranavi", lat: -15.85, lon: -67.57, altitude: "1,400–2,000 m", harvest: "Jun–Oct",
          blurb: "Steep tropical valleys below La Paz, where almost all Bolivian coffee grows.",
          coffees: [
            c("Caranavi Washed", "washed", ["typica", "caturra"], ["light", "medium"], [3, 4, 4],
              "citrus, caramel, floral, cocoa", "Clean, sweet and floral.",
              "Citrus and florals | Caramel and cocoa | Cocoa",
              ["pourover", "drip"]),
          ],
        },
      ],
    },
    {
      id: "218", slug: "ecuador", name: "Ecuador",
      blurb: "Small but rising specialty producer in the southern Andes, the home of the Sidra variety.",
      regions: [
        {
          slug: "loja", name: "Loja", lat: -4.0, lon: -79.2, altitude: "1,500–2,100 m", harvest: "May–Sep",
          blurb: "Dry southern highlands; coffees here win national competitions.",
          coffees: [
            c("Loja Washed Sidra", "washed", ["sidra", "typica"], ["light"], [3, 4, 5],
              "floral, peach, honey, citrus", "Floral and juicy, almost Ethiopian in style.",
              "Florals, peach and honey | Honey and stone fruit | Caramel",
              ["pourover", "aeropress"]),
          ],
        },
      ],
    },
    {
      id: "388", slug: "jamaica", name: "Jamaica",
      blurb: "Blue Mountain coffee is legally protected and very expensive, with much of it exported to Japan, traditionally in wooden barrels.",
      regions: [
        {
          slug: "blue-mountains", name: "Blue Mountains", lat: 18.05, lon: -76.6, altitude: "900–1,700 m", harvest: "Sep–Mar",
          blurb: "Misty, cool mountains east of Kingston; only coffee grown in set parishes and altitudes can be called Blue Mountain.",
          coffees: [
            c("Jamaica Blue Mountain", "washed", ["typica"], ["medium"], [3, 3, 4],
              "milk chocolate, nut, sweet herbs, mild citrus", "Famous for being mild, clean and smooth with no bitterness.",
              "Mild citrus and herbs | Milk chocolate, nut and sweet herbs | Toast, loses its subtlety",
              ["drip", "pourover", "frenchpress"]),
          ],
        },
      ],
    },
    {
      id: "840", slug: "usa", name: "United States (Hawaii)",
      blurb: "Hawaii is the only US state with a sizable coffee industry. Kona coffee grows on volcanic slopes on the Big Island; labels saying 'Kona blend' need only 10% Kona (rising to 51% from July 2027).",
      regions: [
        {
          slug: "kona", name: "Kona", lat: 19.55, lon: -155.9, altitude: "150–900 m", harvest: "Aug–Jan",
          blurb: "A narrow belt on the Mauna Loa and Hualālai slopes; afternoon clouds give natural shade.",
          coffees: [
            c("Kona Extra Fancy", "washed", ["typica"], ["medium"], [3, 3, 4],
              "macadamia, milk chocolate, brown sugar, citrus", "Smooth and sweet with a nutty, buttery feel.",
              "Citrus and brown sugar | Macadamia, milk chocolate and brown sugar | Toasty, loses its sweetness",
              ["drip", "pourover", "frenchpress"]),
          ],
        },
        {
          slug: "kau", name: "Kaʻū", lat: 19.15, lon: -155.55, altitude: "300–800 m", harvest: "Aug–Jan",
          blurb: "Southern Big Island district whose coffees won awards in the 2010s.",
          coffees: [
            c("Kaʻū Washed", "washed", ["typica", "caturra"], ["light", "medium"], [3, 3, 4],
              "floral, citrus, caramel", "Floral and sweet, brighter than Kona.",
              "Florals and citrus | Caramel and orange | Caramel and toast",
              ["pourover", "drip"]),
          ],
        },
      ],
    },
  );
})();
