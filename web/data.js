// Small starter catalog for manual entry and fictional sample hauls.
// All are ordinary base items. Enchanted/modded variants need their actual stats.
const wiki = name => `https://skyrim.fandom.com/wiki/${name.replaceAll(' ', '_')}`;
const item = (id, name, category, weight, value, page = name) => ({ id, name, category, weight, value, source: wiki(page) });
export const CATALOG = [
  item('iron-sword', 'Iron Sword', 'Weapons', 9, 25),
  item('steel-sword', 'Steel Sword', 'Weapons', 10, 45),
  item('iron-dagger', 'Iron Dagger', 'Weapons', 2, 10),
  item('nord-sword', 'Ancient Nord Sword', 'Weapons', 12, 13),
  item('nord-bow', 'Ancient Nord Bow', 'Weapons', 12, 45),
  item('iron-arrow', 'Iron Arrow', 'Weapons', 0, 1),
  item('iron-armor', 'Iron Armor', 'Armor', 30, 125),
  item('hide-armor', 'Hide Armor', 'Armor', 5, 50),
  item('iron-shield', 'Iron Shield', 'Armor', 12, 60),
  item('healing', 'Potion of Minor Healing', 'Potions', 0.5, 17),
  item('magicka', 'Potion of Minor Magicka', 'Potions', 0.5, 20),
  item('stamina', 'Potion of Minor Stamina', 'Potions', 0.5, 20),
  item('amethyst', 'Amethyst', 'Valuables', 0.1, 120),
  item('garnet', 'Garnet', 'Valuables', 0.1, 100),
  item('ruby', 'Ruby', 'Valuables', 0.1, 200),
  item('soul-gem', 'Petty Soul Gem (empty)', 'Valuables', 0.1, 10, 'Petty Soul Gem'),
  item('gold', 'Gold', 'Valuables', 0, 1),
  item('iron-ore', 'Iron Ore', 'Materials', 1, 2),
  item('iron-ingot', 'Iron Ingot', 'Materials', 1, 7),
  item('linen', 'Linen Wrap', 'Miscellaneous', 3, 2),
  item('bone-meal', 'Bone Meal', 'Ingredients', 0.5, 5),
  item('venom', 'Frostbite Venom', 'Potions', 0.5, 21),
  item('tusk', 'Mammoth Tusk', 'Materials', 5, 150),
  item('dwarven-ingot', 'Dwarven Metal Ingot', 'Materials', 1, 30),
  item('dwemer-bent', 'Bent Dwemer Scrap Metal', 'Materials', 2, 15),
  item('dwemer-solid', 'Solid Dwemer Metal', 'Materials', 25, 25),
  item('dwemer-cog', 'Dwemer Cog', 'Miscellaneous', 10, 5)
];
// These are deliberately constructed examples, not recorded runs or loot tables.
// Quantities and budgets are chosen to demonstrate different knapsack decisions.
export const SAMPLE_RUNS = [
  {
    id: 'tight-pack', name: 'Embershard Mine — One heavy item or several?', budget: 30,
    description: 'A suit of Iron Armor competes with three smaller finds. Which combination is worth the most?',
    quantities: { 'iron-armor': 1, 'hide-armor': 1, 'iron-shield': 1, 'steel-sword': 1 }
  },
  {
    id: 'greedy-trap', name: 'Halted Stream Camp — The value/weight trap', budget: 40,
    description: 'Taking the best value per weight first looks sensible, but can leave space that no remaining item fits.',
    quantities: { 'iron-shield': 1, 'steel-sword': 1, 'iron-armor': 1 }
  },
  {
    id: 'split-stacks', name: 'Mzulft — How much of each stack?', budget: 7.5,
    description: 'A tiny remaining budget, heavy scrap, and stacks of ingots and potions. You can keep part of a stack.',
    quantities: { 'dwarven-ingot': 8, 'dwemer-bent': 4, 'dwemer-solid': 1, magicka: 3, healing: 4, 'soul-gem': 2 }
  },
  {
    id: 'all-fit', name: 'Embershard Mine — Room for everything', budget: 25,
    description: 'A small haul with plenty of room. A useful baseline: when everything fits, take it all.',
    quantities: { 'iron-sword': 1, 'hide-armor': 1, healing: 2, garnet: 1, 'iron-ore': 3 }
  }
];
