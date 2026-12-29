# Where the data is from

`python3 make_data.py FOLDER` packed these files from the originals. Avara's own license (Apache 2.0) is for its program, not for this data.

| File | From | Terms |
|---|---|---|
| `stars.npz` | The Hipparcos Catalogue, ESA 1997 (ESA SP-1200), from ESA's archive at gea.esac.esa.int: 118,217 of its 118,218 stars (one has no brightness) | Free to use, with this credit |
| `sky.json` | Lines of the constellations and names of stars: d3-celestial, © 2015 Olaf Frohn | BSD 3-Clause, below |
| `earth_day.jpg` | Blue Marble: Next Generation, NASA Earth Observatory, through NASA GIBS | Free to use, with credit to NASA |
| `earth_lights.jpg` | City lights 2012, Suomi NPP VIIRS, NASA, through NASA GIBS | the same |
| `earth_clouds.jpg` | Made from the picture of 23 September 2019 by Terra MODIS, NASA GIBS; the gaps between the passes are filled in | the same |
| `earth_snow.png` | Monthly snow cover of 2019, Terra MODIS, NASA GIBS (January, March, May, July, September, November); land in the polar night is taken as snow | the same |
| `places.json` | Natural Earth | Public domain |
| `residents.json` | United Nations, Department of Economic and Social Affairs, Population Division (2024), International Migrant Stock 2024, © United Nations; regrouped: for each country the parts of its residents by place of birth, "Others" shared out | CC BY 3.0 IGO |
| `molecules.npz` | Proteins: Protein Data Bank, wwpdb.org, entries 4HHB (hemoglobin), 3I40 (insulin), 2LYZ (lysozyme), 1GFL (green fluorescent protein), 1IGT (antibody), 1AOI (nucleosome), 1BL8 (potassium channel), 1UBQ (ubiquitin), 1CRN (crambin), 1MBN (myoglobin), 1J4N (aquaporin), 6LU7 (protease of SARS-CoV-2). Small molecules: 3D conformers of PubChem, National Library of Medicine | CC0 1.0; PubChem: no restrictions by NCBI, with acknowledgment |
| `cards.npz` | Made by `collapse.py cards`: a house of cards that falls, a simulation | Apache 2.0, as the program |
| `machines.npz` | States of [Keimli](https://github.com/jyrkialakuijala/keimli), © Jyrki Alakuijala, with its settings "link machines" for the Motorola 68000, the PDP-11 and the VAX-11/780; `record_machines.mjs` runs it | Apache 2.0 |
| `crystals.npz` | Made by `crystals.py`: when each place freezes, simulations after R. Kobayashi (1993) and C. Reiter (2005) | Apache 2.0, as the program |
| `flags.zip` | Countries: github.com/hampusborgos/country-flags; cantons: Wikimedia Commons ("Wappen ... matt.svg", "CHE Bern COA.svg", "Coat of arms of canton of St. Gallen.svg") | Public domain; the use of flags and arms can be limited by other laws |

Maps are not here: `maps.py` fetches them for each film from OpenStreetMap. That data is © OpenStreetMap contributors, under the Open Database License (openstreetmap.org/copyright).

## License of d3-celestial

Copyright (c) 2015, Olaf Frohn
All rights reserved.

Redistribution and use in source and binary forms, with or without modification, are permitted provided that the following conditions are met:

1. Redistributions of source code must retain the above copyright notice, this list of conditions and the following disclaimer.

2. Redistributions in binary form must reproduce the above copyright notice, this list of conditions and the following disclaimer in the documentation and/or other materials provided with the distribution.

3. Neither the name of the copyright holder nor the names of its contributors may be used to endorse or promote products derived from this software without specific prior written permission.

THIS SOFTWARE IS PROVIDED BY THE COPYRIGHT HOLDERS AND CONTRIBUTORS "AS IS" AND ANY EXPRESS OR IMPLIED WARRANTIES, INCLUDING, BUT NOT LIMITED TO, THE IMPLIED WARRANTIES OF MERCHANTABILITY AND FITNESS FOR A PARTICULAR PURPOSE ARE DISCLAIMED. IN NO EVENT SHALL THE COPYRIGHT HOLDER OR CONTRIBUTORS BE LIABLE FOR ANY DIRECT, INDIRECT, INCIDENTAL, SPECIAL, EXEMPLARY, OR CONSEQUENTIAL DAMAGES (INCLUDING, BUT NOT LIMITED TO, PROCUREMENT OF SUBSTITUTE GOODS OR SERVICES; LOSS OF USE, DATA, OR PROFITS; OR BUSINESS INTERRUPTION) HOWEVER CAUSED AND ON ANY THEORY OF LIABILITY, WHETHER IN CONTRACT, STRICT LIABILITY, OR TORT (INCLUDING NEGLIGENCE OR OTHERWISE) ARISING IN ANY WAY OUT OF THE USE OF THIS SOFTWARE, EVEN IF ADVISED OF THE POSSIBILITY OF SUCH DAMAGE.