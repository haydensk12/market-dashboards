/* Coffee Atlas: Asia-Pacific and the Middle East. Same format as coffee-africa.js. */
(function () {
  const C = window.COFFEE_ATLAS, c = C.c;
  C.countries.push(
    {
      id: "887", slug: "yemen", name: "Yemen",
      blurb: "Where coffee was first cultivated and brewed, by the 1400s. The port of Mocha shipped it to the world, which is why 'mocha' still means coffee. Beans are dried in the cherry on rooftops and terraces, as they were centuries ago.",
      regions: [
        {
          slug: "haraz", name: "Haraz", lat: 15.15, lon: 43.6, altitude: "1,800–2,500 m", harvest: "Oct–Feb",
          blurb: "Terraced mountains west of Sana'a; ancient, drought-hardy trees produce tiny yields.",
          coffees: [
            c("Yemen Haraz Natural", "natural", ["yemenia", "typica"], ["medium"], [4, 3, 4],
              "dried fruit, red wine, cardamom, dark chocolate", "Wild, complex and winey with spice and dried fruit.",
              "Dried apricot and wine, bright | Dried fruit, spice and chocolate | Dark chocolate and spice",
              ["ibrik", "frenchpress", "espresso"], { note: "Mocha-Java, the oldest coffee blend, paired Yemeni and Javanese beans." }),
          ],
        },
      ],
    },
    {
      id: "360", slug: "indonesia", name: "Indonesia",
      blurb: "The Dutch planted coffee on Java in the 1690s, giving coffee the nickname 'java'. Today Sumatra and Sulawesi are known for wet-hulling, which creates heavy, earthy, low-acid coffees.",
      regions: [
        {
          slug: "sumatra-gayo", name: "Sumatra: Aceh Gayo", lat: 4.6, lon: 96.85, altitude: "1,200–1,600 m", harvest: "Oct–Jun",
          blurb: "Highlands around Lake Tawar in northern Sumatra; smallholders wet-hull their coffee in the humid climate.",
          coffees: [
            c("Sumatra Gayo Wet-hulled", "wet-hulled", ["catimor", "typica"], ["medium", "dark"], [5, 2, 3],
              "cedar, earth, dark chocolate, herbs, tobacco", "Syrupy and earthy with cedar and herbs; very low acidity.",
              "Herbal and odd: rarely roasted light | Cedar, herbs and dark chocolate | Earth, tobacco and bittersweet chocolate, very heavy",
              ["frenchpress", "coldbrew", "espresso"]),
          ],
        },
        {
          slug: "sumatra-mandheling", name: "Sumatra: Mandheling", lat: 2.3, lon: 98.9, altitude: "1,100–1,500 m", harvest: "Oct–Jun",
          blurb: "Lake Toba and Lintong highlands in North Sumatra; 'Mandheling' is a trade name from the Mandailing people.",
          coffees: [
            c("Sumatra Mandheling", "wet-hulled", ["catimor", "typica"], ["dark"], [5, 1, 3],
              "earth, dark chocolate, spice, molasses", "Heavy, low-acid and earthy: the classic dark-roast single origin.",
              "Not recommended light | Spice and earth | Dark chocolate, molasses and spice, syrupy",
              ["frenchpress", "coldbrew", "moka"]),
          ],
        },
        {
          slug: "java", name: "Java: Ijen", lat: -7.95, lon: 114.1, altitude: "1,000–1,600 m", harvest: "Jun–Oct",
          blurb: "The Ijen Plateau in East Java, where old Dutch estates still grow coffee; washed rather than wet-hulled.",
          coffees: [
            c("Java Estate Ijen", "washed", ["typica", "s795"], ["medium"], [4, 2, 3],
              "dark chocolate, cedar, spice, molasses", "Heavy and smooth with a cleaner finish than Sumatra.",
              "Herbal and woody | Chocolate, cedar and spice | Molasses and dark chocolate",
              ["espresso", "frenchpress"]),
          ],
        },
        {
          slug: "sulawesi-toraja", name: "Sulawesi: Toraja", lat: -3.05, lon: 119.85, altitude: "1,400–1,900 m", harvest: "May–Oct",
          blurb: "Mountain homeland of the Toraja people in South Sulawesi.",
          coffees: [
            c("Sulawesi Toraja", "wet-hulled", ["typica", "s795"], ["medium", "dark"], [4, 2, 4],
              "dark chocolate, spice, caramel, earth", "Rich, spicy and earthy with more sweetness than Sumatra.",
              "Herbal | Caramel, spice and chocolate | Dark chocolate and earth",
              ["frenchpress", "espresso", "moka"]),
          ],
        },
      ],
    },
    {
      id: "356", slug: "india", name: "India",
      blurb: "Legend says the Sufi Baba Budan smuggled seven coffee seeds from Yemen in the 1600s. Coffee grows under shade trees with pepper and cardamom in the southwest, and India is known for monsooned coffee.",
      regions: [
        {
          slug: "chikmagalur", name: "Chikmagalur", lat: 13.3, lon: 75.77, altitude: "1,000–1,500 m", harvest: "Nov–Feb",
          blurb: "Karnataka hills where Baba Budan planted the first seeds; coffee is shaded by silver oak and interplanted with spices.",
          coffees: [
            c("Chikmagalur Washed Arabica", "washed", ["s795", "kent"], ["medium"], [3, 2, 4],
              "cocoa, spice, nut, low acid", "Soft and low-acid with cocoa and a hint of spice.",
              "Mild spice, thin | Cocoa, nut and spice | Dark cocoa",
              ["moka", "drip", "espresso"]),
          ],
        },
        {
          slug: "malabar", name: "Malabar Coast", lat: 12.9, lon: 74.9, altitude: "Sea level (processing)", harvest: "Monsooned Jun–Sep",
          blurb: "Warehouses near Mangalore open their walls to the monsoon so beans soak up humid air, recreating the taste of coffee that once spent months at sea.",
          coffees: [
            c("Monsooned Malabar", "monsooned", ["kent", "s795"], ["dark"], [5, 1, 3],
              "earth, spice, tobacco, wood", "Mellow, musty-sweet and nearly acid-free; heavy body.",
              "Not recommended | Spice and wood | Tobacco, earth and spice, smooth",
              ["espresso", "frenchpress", "coldbrew"], { note: "Popular in espresso blends for body and low acidity." }),
          ],
        },
      ],
    },
    {
      id: "598", slug: "papua-new-guinea", name: "Papua New Guinea",
      blurb: "Today's coffee traces to Jamaican Blue Mountain seed planted in the late 1920s, which spread into the highlands in the 1930s; most is now grown in village gardens there.",
      regions: [
        {
          slug: "western-highlands", name: "Western Highlands", lat: -5.86, lon: 144.23, altitude: "1,400–1,900 m", harvest: "Apr–Sep",
          blurb: "The Wahgi Valley around Mount Hagen, with fertile volcanic soil.",
          coffees: [
            c("Waghi Valley Washed", "washed", ["typica", "bourbon"], ["medium"], [4, 3, 4],
              "tropical fruit, cocoa, cedar, brown sugar", "Full and sweet with tropical fruit over cocoa.",
              "Tropical fruit and citrus | Cocoa, brown sugar and fruit | Cedar and dark chocolate",
              ["frenchpress", "drip", "espresso"]),
          ],
        },
      ],
    },
    {
      id: "704", slug: "vietnam", name: "Vietnam",
      blurb: "The world's second-largest producer, almost all Robusta from the Central Highlands. Vietnamese coffee culture is famous for the phin filter and iced coffee with condensed milk.",
      regions: [
        {
          slug: "central-highlands", name: "Central Highlands", lat: 12.67, lon: 108.04, altitude: "500–800 m", harvest: "Oct–Jan",
          blurb: "Buôn Ma Thuột in Đắk Lắk province, the 'coffee capital' of Vietnam.",
          coffees: [
            c("Đắk Lắk Robusta", "natural", ["robusta"], ["dark"], [5, 1, 2],
              "dark chocolate, roasted nut, earth, bitter cocoa", "Bold, bitter and very strong; made for condensed milk.",
              "Not recommended | Nutty and rough | Dark chocolate and roasted nut, thick and strong",
              ["phin", "espresso", "coldbrew"]),
          ],
        },
        {
          slug: "da-lat", name: "Đà Lạt", lat: 11.94, lon: 108.44, altitude: "1,400–1,600 m", harvest: "Oct–Jan",
          blurb: "Cool Lâm Đồng plateau where Vietnam's Arabica grows.",
          coffees: [
            c("Đà Lạt Arabica", "washed", ["catimor"], ["medium"], [3, 3, 3],
              "cocoa, nut, citrus", "Light and mild with cocoa.",
              "Citrus, herbal | Cocoa and nut | Dark cocoa",
              ["drip", "phin"]),
          ],
        },
      ],
    },
    {
      id: "156", slug: "china", name: "China",
      blurb: "Yunnan, famous for tea, now grows nearly all of China's coffee, and quality is rising fast as specialty buyers arrive.",
      regions: [
        {
          slug: "yunnan", name: "Yunnan: Pu'er", lat: 22.8, lon: 100.97, altitude: "1,000–1,600 m", harvest: "Nov–Mar",
          blurb: "Subtropical hills around Pu'er city, better known for tea.",
          coffees: [
            c("Yunnan Pu'er Natural", "natural", ["catimor"], ["medium"], [3, 3, 4],
              "brown sugar, plum, black tea, cocoa", "Sweet and fruity with a tea-like finish.",
              "Plum and black tea | Brown sugar, plum and cocoa | Cocoa and toast",
              ["drip", "aeropress"]),
          ],
        },
      ],
    },
  );
})();
