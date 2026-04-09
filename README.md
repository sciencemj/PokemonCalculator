# Pokemon Calculator
## Feature
- This is an TUI program showing table, chart and get user input(string)!
- when given a input including two pokemon inspect the speed possibility between two pokemon(in korean or english, typo correction included)
- consider the pokemons' base speed stat and simulate the nature(x1 or x1.1 or x0.9 speed) and effort point(as 0 to 32), and item(choice scarf - x1.5 speed)
- then give user a table that inspect the speed possiblity between two pokemon (when both max speed, how to overtake the other pokemon, when both low speed)
- And based on LLM(gemini API or Ollama local llm) give user a final analysis.
## Development
- Use uv for project manage
- Scrap pokemon stat data from here https://pokemondb.net/pokedex/all and save as csv for use in program
- Scrap pokemon korean name from https://bulbapedia.bulbagarden.net/wiki/List_of_Korean_Pok%C3%A9mon_names and save as csv for use in program
- read https://ai.google.dev/gemini-api/docs/quickstart for gemini-api setting (default model is Gemini 3.1 Flash Lite)
- read https://github.com/ollama/ollama-python for ollama python library (default model is gemma4:e2b)
- The Pokémon speed formula (Gen III-IX) determines the final speed stat using:$Stat = (\lfloor(\lfloor(2 \times \text{Base} + \text{IV} + \lfloor0.25 \times \text{EV}\rfloor) \times \frac{\text{Level}}{100}\rfloor + 5) \times \text{Nature}\rfloor)$
## Scheduled
- there will be update for more like attacking and defending simulate
