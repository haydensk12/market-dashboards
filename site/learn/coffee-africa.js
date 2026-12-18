/* Coffee Atlas: Africa. Country: {id (ISO numeric, matches world-map.js), slug, name, blurb, regions}.
   Region: {slug, name, lat, lon, altitude, harvest, blurb, coffees}. Coffees use C.c (see coffee-varieties.js). */
(function () {
  const C = window.COFFEE_ATLAS, c = C.c;
  C.countries.push(
    {
      id: "231", slug: "ethiopia", name: "Ethiopia",
      blurb: "The birthplace of Arabica, where coffee still grows wild in the forests. Africa's largest producer, it drinks about half its own crop, often in a slow coffee ceremony. Thousands of local 'heirloom' varieties give it the most floral, fruity coffees in the world.",
      regions: [
        {
          slug: "yirgacheffe", name: "Yirgacheffe", lat: 6.16, lon: 38.2, altitude: "1,750–2,200 m", harvest: "Oct–Jan",
          blurb: "A small district in the Gedeo zone that became a byword for elegant, floral washed coffee. Tiny family plots deliver cherries to shared washing stations.",
          coffees: [
            c("Yirgacheffe Washed", "washed", ["heirloom"], ["light"], [2, 5, 4],
              "jasmine, bergamot, lemon, peach, black tea", "Delicate and tea-like, with flowers and citrus: the reference point for light-roast coffee.",
              "Jasmine, lemon and bergamot, like Earl Grey | Peach and honey, florals softer | Florals lost; toasty with lemon peel",
              ["pourover", "aeropress", "drip"]),
            c("Yirgacheffe Natural", "natural", ["heirloom"], ["light", "medium"], [3, 4, 5],
              "blueberry, strawberry, dark chocolate, red wine", "Dried in the whole cherry, so it tastes of ripe berries: big, jammy and sweet.",
              "Blueberry and strawberry candy, winey | Blueberry jam and chocolate, the sweet spot | Chocolate with a faint berry edge",
              ["pourover", "aeropress", "espresso"]),
          ],
        },
        {
          slug: "sidama", name: "Sidama", lat: 6.75, lon: 38.5, altitude: "1,500–2,200 m", harvest: "Oct–Jan",
          blurb: "A large, high region south of Lake Hawassa (Yirgacheffe was once counted inside it). Coffees are a little rounder and sweeter than Yirgacheffe.",
          coffees: [
            c("Sidama Washed", "washed", ["heirloom"], ["light", "medium"], [3, 4, 4],
              "lemon, apricot, honey, floral", "Bright and sweet with stone fruit and a soft floral lift.",
              "Lemon, apricot and florals | Honey, apricot and milk chocolate | Caramel and toast, little fruit",
              ["pourover", "drip", "aeropress"]),
          ],
        },
        {
          slug: "guji", name: "Guji", lat: 5.85, lon: 38.95, altitude: "1,800–2,300 m", harvest: "Nov–Jan",
          blurb: "Forested highlands east of Yirgacheffe that rose to fame in the 2010s for vivid, fruit-bomb natural coffees.",
          coffees: [
            c("Guji Natural", "natural", ["heirloom"], ["light"], [3, 4, 5],
              "strawberry, mango, jasmine, cocoa", "Tropical and berry fruit with flowers on top; sweet as candy.",
              "Strawberry, mango and jasmine | Berry jam and cocoa | Cocoa and dried fruit",
              ["aeropress", "pourover"]),
          ],
        },
        {
          slug: "harrar", name: "Harrar", lat: 9.31, lon: 42.12, altitude: "1,500–2,100 m", harvest: "Oct–Feb",
          blurb: "Dry eastern highlands near the old walled city of Harar. Coffee is sun-dried in the cherry, the way it has been for centuries, and was traded across the Red Sea.",
          coffees: [
            c("Harrar Longberry Natural", "natural", ["heirloom"], ["medium"], [4, 3, 4],
              "blueberry jam, red wine, cardamom, cocoa", "Wild and rustic: jammy berries, spice and a winey, heavy body.",
              "Wild berries, very winey | Blueberry jam, spice and cocoa | Dark chocolate and spice",
              ["espresso", "ibrik", "frenchpress"]),
          ],
        },
      ],
    },
    {
      id: "404", slug: "kenya", name: "Kenya",
      blurb: "Famous for intense, juicy acidity and blackcurrant flavor from the SL28 and SL34 varieties, grown on red volcanic soil around Mount Kenya. Coffee is sold by grade (AA = large, screen-18 beans, the top standard grade) through a weekly auction in Nairobi.",
      regions: [
        {
          slug: "nyeri", name: "Nyeri", lat: -0.42, lon: 36.95, altitude: "1,600–2,000 m", harvest: "Oct–Dec (main), May–Jul (fly crop)",
          blurb: "Between the Aberdare Range and Mount Kenya. Smallholder cooperatives run washing stations using Kenya's double-soak fermentation, which sharpens clarity.",
          coffees: [
            c("Nyeri AA", "washed", ["sl28", "sl34"], ["light"], [3, 5, 4],
              "blackcurrant, grapefruit, tomato, brown sugar", "Juicy and electric, with blackcurrant and a savory tomato-like tang.",
              "Blackcurrant and grapefruit, very juicy | Blackberry and brown sugar | Dark berry and bitter cocoa",
              ["pourover", "aeropress", "drip"]),
          ],
        },
        {
          slug: "kirinyaga", name: "Kirinyaga", lat: -0.5, lon: 37.3, altitude: "1,500–1,900 m", harvest: "Oct–Dec",
          blurb: "On the southern slopes of Mount Kenya; dense, sweet coffees from cooperatives such as those around Kii and Karimikui.",
          coffees: [
            c("Kirinyaga AB", "washed", ["sl28", "sl34", "ruiru-11", "batian"], ["light", "medium"], [3, 5, 4],
              "blackberry, cherry, hibiscus, molasses", "Rich berry fruit and a floral, hibiscus tang over a syrupy sweetness.",
              "Hibiscus and cherry, tart | Blackberry and molasses | Molasses and dark chocolate",
              ["pourover", "drip", "aeropress"]),
          ],
        },
      ],
    },
    {
      id: "646", slug: "rwanda", name: "Rwanda",
      blurb: "The 'land of a thousand hills' grows almost all Bourbon at high altitude. After 1994, washing stations helped rebuild rural income, and Rwanda became a specialty-coffee success story.",
      regions: [
        {
          slug: "lake-kivu", name: "Lake Kivu", lat: -2.1, lon: 29.3, altitude: "1,500–2,000 m", harvest: "Mar–Jul",
          blurb: "Steep hills above the lake's eastern shore in the Western Province; cool lake air slows ripening.",
          coffees: [
            c("Lake Kivu Washed Bourbon", "washed", ["bourbon"], ["light", "medium"], [3, 4, 4],
              "red apple, orange, black tea, caramel", "Sweet and juicy, with red fruit and a tea-like finish.",
              "Orange, red apple and black tea | Caramel and baked apple | Caramel and toast",
              ["aeropress", "pourover", "drip"]),
          ],
        },
        {
          slug: "huye", name: "Huye", lat: -2.6, lon: 29.75, altitude: "1,700–2,000 m", harvest: "Mar–Jul",
          blurb: "Southern Province around the university town of Huye (Butare), home to some of Rwanda's best-known washing stations.",
          coffees: [
            c("Huye Natural", "natural", ["bourbon"], ["light", "medium"], [3, 3, 5],
              "raspberry, plum, milk chocolate, rose", "Ripe red fruit and chocolate, fuller than the washed lots.",
              "Raspberry and rose | Plum and milk chocolate | Chocolate and dried fruit",
              ["aeropress", "pourover"]),
          ],
        },
      ],
    },
    {
      id: "108", slug: "burundi", name: "Burundi",
      blurb: "Rwanda's southern neighbor with similar high hills and Bourbon trees; tiny farms average about 200 coffee trees each.",
      regions: [
        {
          slug: "kayanza", name: "Kayanza", lat: -2.92, lon: 29.63, altitude: "1,700–2,000 m", harvest: "Mar–Jul",
          blurb: "Northern highlands bordering Rwanda, Burundi's most celebrated coffee province.",
          coffees: [
            c("Kayanza Washed Bourbon", "washed", ["bourbon"], ["light"], [3, 4, 4],
              "red currant, cranberry, black tea, honey", "Tart red fruit and a clean, tea-like sweetness.",
              "Cranberry, red currant and black tea | Honey and red apple | Toast and caramel",
              ["pourover", "aeropress"], { note: "East African 'potato defect' occasionally spoils a cup with a raw-potato smell; good roasters screen for it." }),
          ],
        },
      ],
    },
    {
      id: "834", slug: "tanzania", name: "Tanzania",
      blurb: "Coffee grows on the slopes of Kilimanjaro and Mount Meru in the north and around Mbeya in the south. Tanzania is famous for peaberries: single round beans from cherries that grew one seed instead of two.",
      regions: [
        {
          slug: "kilimanjaro", name: "Kilimanjaro", lat: -3.2, lon: 37.35, altitude: "1,400–1,800 m", harvest: "Jul–Dec",
          blurb: "Volcanic slopes around Moshi where coffee is often shade-grown alongside bananas by Chagga farmers.",
          coffees: [
            c("Kilimanjaro Peaberry", "washed", ["bourbon", "kent"], ["medium"], [3, 4, 3],
              "black currant, lemon, cocoa, brown sugar", "Bright and winey with a sweet cocoa finish; peaberries roast evenly.",
              "Lemon and black currant, sharp | Black currant, brown sugar and cocoa | Cocoa and toast",
              ["drip", "pourover", "aeropress"]),
          ],
        },
      ],
    },
    {
      id: "800", slug: "uganda", name: "Uganda",
      blurb: "Africa's biggest coffee exporter by volume, mostly Robusta, which is native to Uganda's forests. High-grown Arabica comes from Mount Elgon on the Kenyan border.",
      regions: [
        {
          slug: "mount-elgon", name: "Mount Elgon", lat: 1.15, lon: 34.55, altitude: "1,600–2,300 m (Arabica); Robusta lower", harvest: "Oct–Feb",
          blurb: "The Bugisu Arabica zone on an extinct volcano's slopes; lower central and western Uganda grows Robusta.",
          coffees: [
            c("Mount Elgon Bugisu AA", "washed", ["sl14", "sl28"], ["medium"], [4, 3, 4],
              "red fruit, chocolate, brown sugar, citrus", "Full and sweet, with gentle fruit and chocolate.",
              "Red fruit and citrus | Chocolate, brown sugar and red fruit | Dark chocolate",
              ["drip", "frenchpress", "espresso"]),
            c("Ugandan Robusta", "natural", ["robusta"], ["dark"], [5, 1, 2],
              "dark chocolate, peanut, earth, tobacco", "Heavy, bitter-sweet and high in caffeine; Uganda grows some of the best Robusta.",
              "Rarely roasted light: grassy and harsh | Peanut and cocoa, rough edges | Dark chocolate and roasted nut, thick crema",
              ["espresso", "phin", "moka"], { note: "Robusta has roughly twice the caffeine of Arabica." }),
          ],
        },
      ],
    },
  );
})();
