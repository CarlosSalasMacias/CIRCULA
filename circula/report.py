"""Borrador .docx (APA 7) de CIRCULA, al estilo del borrador de BiblioTopic.

Interfaz y narrativa en español; tablas y figuras en inglés. Métodos y Resultados se redactan completos;
Resumen, Discusión y Conclusiones son semiautomáticos o esquemas guiados; la Introducción es un esquema CARS sin
contenido redactado. TODAS las cifras del texto salen de las mismas variables que las tablas (diccionario R de
`pipeline.Session.run`): no hay números escritos a mano salvo las cifras publicadas del caso de referencia
(Leiva-González et al., 2025), que se citan con su página.
"""
from __future__ import annotations

import inspect
import io
import math
import re

import numpy as np

from . import cases, catalog, model, optimizer, plotting

# Análogos citados en los supuestos del caso de estudio (catalog.CASE_ASSUMPTIONS); solo fuera de los casos de validación.
CASE_REFERENCES = [
    # análogos de la prensa de tornillo (Table S1) y costo de referencia; Stepovoy solo verificado en el resumen
    "Ozturk, A. B., Jakovljevic, N., Semaan, G., & Kumar, G. (2025). Spent coffee grains (SCG) to biofuels: A "
    "comparative techno-economic evaluation for hydrogen and methane production. *Biomass and Bioenergy, 202*, 108220. "
    "https://doi.org/10.1016/j.biombioe.2025.108220",
    "Rolz, C., Menchú, J. F., de Arriola, M. C., & de Micheo, F. (1980). Pressing of coffee pulp. *Agricultural "
    "Wastes, 2*(3), 207–214. https://doi.org/10.1016/0141-4607(80)90017-7",
    "Scholz, V., Daries, W., & Rinder, R. (2009). Mechanische Entwässerung von Silage. *Landtechnik, 64*(5), 333–335. "
    "https://doi.org/10.15150/lt.2009.687",
    "Stepovoy, A. S., Bakin, I. A., Glotova, I. A., Vysotskaya, E. A., & Shakhov, S. V. (2026). Problems and "
    "prospective directions for improvement beet pulp drying technology. *Agro-Industrial Technologies of Central "
    "Russia, 40*(2), 58–77. https://doi.org/10.24888/2541-7835-2026-40-2-58-77",
    "Díaz Molina, N. A., Sosa Olivier, J. A., Laines Canepa, J. R., Solis Silvan, R., & Figueiras Jaramillo, D. A. "
    "(2024). Evaluation of the bioenergy potential of agricultural and agroindustrial waste generated in southeastern "
    "Mexico. *AIMS Energy, 12*(5), 984–1009. https://doi.org/10.3934/energy.2024046",
    "Estrada-Botello, M. A., Gayosso-Rodríguez, S., Pérez-Cabrera, C. A., & Villanueva-Couoh, E. (2024). "
    "Caracterización física y química de residuos orgánicos locales con uso potencial como componentes de sustratos "
    "hortícolas. *Bioagro, 36*(2), 211–222. https://doi.org/10.51372/bioagro362.9",
    "Jekayinfa, S. O., & Enweremadu, C. C. (2026). Influence of processing parameters on the quality of cocoa pod "
    "husk biomass pellets. *Biofuels, 17*(2), 286–306. https://doi.org/10.1080/17597269.2025.2524905",
    "Jenkins, T. L., & Sutherland, J. W. (2014). A cost model for forest-based biofuel production and its "
    "application to optimal facility size determination. *Forest Policy and Economics, 38*, 32–39. "
    "https://doi.org/10.1016/j.forpol.2013.08.004",
    "Ramirez, A. D., Rivela, B., Boero, A., & Melendres, A. M. (2019). Lights and shadows of the environmental "
    "impacts of fossil-based electricity generation technologies: A contribution based on the Ecuadorian experience. "
    "*Energy Policy, 125*, 467–477. https://doi.org/10.1016/j.enpol.2018.11.005",
    "Ramirez, A. D., Boero, A., Rivela, B., Melendres, A. M., Espinoza, S., & Salas, D. A. (2020). Life cycle "
    "methods to analyze the environmental sustainability of electricity generation in Ecuador: Is decarbonization "
    "the right path? *Renewable and Sustainable Energy Reviews, 134*, 110373. https://doi.org/10.1016/j.rser.2020.110373",
    "Villasana, Y., Armenise, S., Ábrego, J., Atienza-Martínez, M., Hablich, K., Bimbela, F., Cornejo, A., & "
    "Gandía, L. M. (2023). Exploring a low-cost valorization route for Amazonian cocoa pod husks through "
    "thermochemical and catalytic upgrading of pyrolysis vapors. *ACS Omega, 8*(40), 37610–37621. "
    "https://doi.org/10.1021/acsomega.3c06672",
    "González-Arias, J., Baena-Moreno, F. M., Sánchez, M. E., & Cara-Jiménez, J. (2021). Optimizing hydrothermal "
    "carbonization of olive tree pruning: A techno-economic analysis based on experimental results. *Science of the "
    "Total Environment, 784*, 147169. https://doi.org/10.1016/j.scitotenv.2021.147169",
    "Kamaruzaman, N., Kansha, Y., Abbas, A., & Abdul Manaf, N. (2024). Unlocking the techno-economic potential of "
    "biomass gasification for power generation: Comparative analysis across diverse plant capacities. *Waste "
    "Management, 189*, 219–229. https://doi.org/10.1016/j.wasman.2024.08.020",
    "Lucian, M., & Fiori, L. (2017). Hydrothermal carbonization of waste biomass: Process design, modeling, energy "
    "efficiency and cost analysis. *Energies, 10*(2), 211. https://doi.org/10.3390/en10020211",
]

REFERENCES = [
    "Bagheri, M., & Wetterlund, E. (2023). Introducing hydrothermal carbonization to sewage sludge treatment "
    "systems—a way of improving energy recovery and economic performance? *Waste Management, 170*, 131–143. "
    "https://doi.org/10.1016/j.wasman.2023.08.006",
    "Guo, S., Dong, X., Wu, T., Shi, F., & Zhu, C. (2015). Characteristic evolution of hydrochar from hydrothermal "
    "carbonization of corn stalk. *Journal of Analytical and Applied Pyrolysis, 116*, 1–9. "
    "https://doi.org/10.1016/j.jaap.2015.10.015",
    "Ministerio de Ambiente y Energía, Comisión Técnica de Determinación de Factores de Emisión, & Operador "
    "Nacional de Electricidad CENACE. (2026). *Factor de emisión de CO2 del Sistema Nacional Interconectado "
    "(S.N.I.): Informe 2025*. CENACE.",
    "Saba, A., McGaughy, K., & Reza, M. T. (2019). Techno-economic assessment of co-hydrothermal carbonization of a "
    "coal-miscanthus blend. *Energies, 12*(4), 630. https://doi.org/10.3390/en12040630",
    "Alkunaydiri, A. A. M., Mu'azu, N. D., & Jagaba, A. H. (2026). Techno-economic assessment of integrated "
    "wastewater technologies for sustainable treatment of highly loaded landfill leachate using GPS-X. "
    "*Bioengineering, 13*(3), 359. https://doi.org/10.3390/bioengineering13030359",
    "Bridgwater, A. V., Toft, A. J., & Brammer, J. G. (2002). A techno-economic comparison of power production by "
    "biomass fast pyrolysis with gasification and combustion. *Renewable and Sustainable Energy Reviews, 6*(3), 181–246. "
    "https://doi.org/10.1016/S1364-0321(01)00010-7",
    "Li, J., Tang, W. Z., & Gu, L. (2023). Energy efficiency assessment of China wastewater treatment plants by unit "
    "energy consumption per kg COD removed. *Environmental Technology, 44*(2), 278–292. "
    "https://doi.org/10.1080/09593330.2021.1969596",
    "Mielcarek, A., Lubińska, R., Rodziewicz, J., & Janczukowicz, W. (2025). Energy efficiency assessment of "
    "wastewater treatment plants: Analyzing energy consumption and biogas recovery potential. *Energies, 18*(19), "
    "5277. https://doi.org/10.3390/en18195277",
    "Armendáriz, E., Andrián, L. G., Contreras, E., & Hirs, J. (2021). *Planificación y priorización ex ante de la "
    "inversión pública en los países andinos* (Nota técnica IDB-TN-2171). Banco Interamericano de Desarrollo. "
    "https://doi.org/10.18235/0003320",
    "Castillo, J. G., & Zhangallimbay, D. (2021). La tasa social de descuento en la evaluación de proyectos de "
    "inversión: una aplicación para el Ecuador. *Revista de la CEPAL*, (134), 77–98. "
    "https://hdl.handle.net/11362/47285",
    "Agencia de Regulación y Control de Electricidad. (2026a). *Pliego tarifario del Servicio Público de Energía "
    "Eléctrica año 2026* (Resolución Nro. ARCONEL-029-2025). Recuperado el 20 de diciembre de 2026 de "
    "https://www.gob.ec/sites/default/files/regulations/2026-03/Resolucion-ARCONEL-029-25_Pliegos-Tarifarios-SPEE-SAPG-SCVE-2026h-compressed.pdf",
    "Agencia de Regulación y Control de Electricidad. (2026b). *Estadística anual y multianual del sector eléctrico "
    "ecuatoriano 2025* (ISBN 978-9942-07-946-6). ARCONEL. https://www.arconel.gob.ec",
    "Operador Nacional de Electricidad CENACE. (2026). *Informe anual 2025*. CENACE.",
    "Concejo Metropolitano de Quito. (2025). *Ordenanza Metropolitana No. 090-2025*. Registro Oficial Edición "
    "Especial No. 55, 9 de abril de 2025. Recuperado el 20 de diciembre de 2026 de "
    "https://www.gob.ec/sites/default/files/regulations/2025-07/ORD-090-2025%20TASAS.pdf",
    "Clopper, C. J., & Pearson, E. S. (1934). The use of confidence or fiducial limits illustrated in the case of the "
    "binomial. *Biometrika, 26*(4), 404–413. https://doi.org/10.1093/biomet/26.4.404",
    "Fieller, E. C., Hartley, H. O., & Pearson, E. S. (1957). Tests for rank correlation coefficients. I. "
    "*Biometrika, 44*(3–4), 470–481. https://doi.org/10.1093/biomet/44.3-4.470",
    "Basso, D., Patuzzi, F., Castello, D., Baratieri, M., Rada, E. C., Weiss-Hortala, E., & Fiori, L. (2016). "
    "Agro-industrial waste to solid biofuel through hydrothermal carbonization. *Waste Management, 47*, 114–121. "
    "https://doi.org/10.1016/j.wasman.2015.05.013",
    "Carmona, O. M., Vederza, A., Morales R., A. D., & Lenis, Y. A. (2024). Steady and transient state behavior of a "
    "gasification process under fixed-bed downdraft configuration. *Heliyon, 10*(15), e34781. "
    "https://doi.org/10.1016/j.heliyon.2024.e34781",
    "Conversano, A., Faccini, P., Ozgen, S., Zatti, M., & Viganò, F. (2026). Partial vs total hydrothermal "
    "carbonization: Process design, energy analysis and economic assessment for flexible sewage sludge treatment. "
    "*Biomass and Bioenergy, 209*, 108904. https://doi.org/10.1016/j.biombioe.2025.108904",
    "Dupont, C., Chiriac, R., Gauthier, G., & Toche, F. (2014). Heat capacity measurements of various biomass types "
    "and pyrolysis residues. *Fuel, 115*, 644–651. https://doi.org/10.1016/j.fuel.2013.07.086",
    "Guerrero, J., González García, I., Espinoza, W. D., Carmona-Martínez, A., & Jarauta-Córdoba, C. (2025). "
    "Sustainable production of fermentable gases (H₂ and CO₂) via fluidized bed gasification of wood waste and "
    "hydrochar. *Sustainable Chemistry for Climate Action, 7*, 100150. https://doi.org/10.1016/j.scca.2025.100150",
    "Houshfar, E., Løvås, T., & Skreiberg, Ø. (2012). Experimental investigation on NOx reduction by primary measures "
    "in biomass combustion: Straw, peat, sewage sludge, forest residues and wood pellets. *Energies, 5*(2), 270–290. "
    "https://doi.org/10.3390/en5020270",
    "Ma, Z., Ye, J., Zhao, C., & Zhang, Q. (2015). Gasification of rice husk in a downdraft gasifier: The effect of "
    "equivalence ratio on the gasification performance, properties, and utilization analysis of byproducts of char "
    "and tar. *BioResources, 10*(2), 2888–2902. https://doi.org/10.15376/biores.10.2.2888-2902",
    "Mendoza Martinez, C. L., Sermyagina, E., Saari, J., Silva de Jesus, M., Cardoso, M., Matheus de Almeida, G., & "
    "Vakkilainen, E. (2021). Hydrothermal carbonization of lignocellulosic agro-forest based biomass residues. "
    "*Biomass and Bioenergy, 147*, 106004. https://doi.org/10.1016/j.biombioe.2021.106004",
    "Pawlak-Kruczek, H., Urbanowska, A., Niedzwiecki, L., Czerep, M., Baranowski, M., Aragon-Briceño, C., "
    "Kabsch-Korbutowicz, M., Arora, A., Seruga, P., Wnukowski, M., Mularski, J., Bramer, E., Brem, G., & Pożarlik, A. "
    "(2023). Hydrothermal carbonisation as treatment for effective moisture removal from digestate: Mechanical "
    "dewatering, flashing-off, and condensates' processing. *Energies, 16*(13), 5102. "
    "https://doi.org/10.3390/en16135102",
    "Smith, A. M., Singh, S., & Ross, A. B. (2016). Fate of inorganic material during hydrothermal carbonisation of "
    "biomass: Influence of feedstock on combustion behaviour of hydrochar. *Fuel, 169*, 135–145. "
    "https://doi.org/10.1016/j.fuel.2015.12.006",
    "Henderson, A. D., Niblick, B., Golden, H. E., & Bare, J. C. (2021). Modeling spatially resolved characterization "
    "factors for eutrophication potential in life cycle assessment. *The International Journal of Life Cycle "
    "Assessment, 26*(9), 1832–1846. https://doi.org/10.1007/s11367-021-01956-4",
    "Ramirez, A. D., Rivela, B., Boero, A. J., Melendres, A. M., & Espinoza, S. (2015). Life cycle assessment of the "
    "electricity network in Ecuador. *VI Conferencia Internacional de Análisis de Ciclo de Vida en Latinoamérica "
    "(CILCA 2015)*.",
    "Bare, J. (2011). TRACI 2.0: The tool for the reduction and assessment of chemical and other environmental "
    "impacts 2.0. *Clean Technologies and Environmental Policy, 13*(5), 687–696. "
    "https://doi.org/10.1007/s10098-010-0338-9",
    "Bare, J. (2012). *Tool for the Reduction and Assessment of Chemical and Other Environmental Impacts (TRACI) "
    "version 2.1: User's manual* (EPA/600/R-12/554). U.S. Environmental Protection Agency. "
    "https://www.epa.gov/chemical-research/tool-reduction-and-assessment-chemicals-and-other-environmental-impacts-traci",
    "Carmo-Calado, L., Hermoso-Orzáez, M. J., Diaz-Perete, D., La Cal-Herrera, J., Brito, P., & Terrados-Cepeda, J. "
    "(2023). Experimental research on the production of hydrogen-rich synthesis gas via the air-gasification of olive "
    "pomace: A comparison between an updraft bubbling bed and a downdraft fixed bed. *Hydrogen, 4*(4), 726–745. "
    "https://doi.org/10.3390/hydrogen4040046",
    "Cerone, N., & Zimbardi, F. (2018). Gasification of agroresidues for syngas production. *Energies, 11*(5), 1280. "
    "https://doi.org/10.3390/en11051280",
    "Cerone, N., Zimbardi, F., Villone, A., Strjiugas, N., & Kiyikci, E. G. (2016). Gasification of wood and "
    "torrefied wood with air, oxygen, and steam in a fixed-bed pilot plant. *Energy & Fuels, 30*(5), 4034–4043. "
    "https://doi.org/10.1021/acs.energyfuels.6b00126",
    "Channiwala, S. A., & Parikh, P. P. (2002). A unified correlation for estimating HHV of solid, liquid and "
    "gaseous fuels. *Fuel, 81*(8), 1051–1063. https://doi.org/10.1016/S0016-2361(01)00131-4",
    "Corvalán, C., Espinoza Pérez, A. T., Díaz-Robles, L. A., Cubillos, F., Vallejo, F., Gómez, J., Pino-Cortés, E., "
    "Espinoza-Pérez, L., Pelz, S. K., Paczkowski, S., Rumberg, M., Carrasco, S., Silva, J., Lapuerta, M., "
    "Cereceda-Balic, F., Pazo, A., Monedero, E., & Figueroa Meriño, J. (2021). Life cycle assessment for hydrothermal carbonization of urban organic solid waste in comparison with "
    "gasification process: A case study of Southern Chile. *Environmental Progress & Sustainable Energy, 40*(6), e13688. "
    "https://doi.org/10.1002/ep.13688",
    "Deb, K., Pratap, A., Agarwal, S., & Meyarivan, T. (2002). A fast and elitist multiobjective genetic "
    "algorithm: NSGA-II. *IEEE Transactions on Evolutionary Computation, 6*(2), 182–197. "
    "https://doi.org/10.1109/4235.996017",
    "Funke, A., & Ziegler, F. (2010). Hydrothermal carbonization of biomass: A summary and discussion of chemical "
    "mechanisms for process engineering. *Biofuels, Bioproducts and Biorefining, 4*(2), 160–177. "
    "https://doi.org/10.1002/bbb.198",
    "Golecha, R., & Gan, J. (2016). Biomass transport cost from field to conversion facility when biomass yield "
    "density and road network vary with transport radius. *Applied Energy, 164*, 321–331. "
    "https://doi.org/10.1016/j.apenergy.2015.11.070",
    "Gunarathne, D. S., Mueller, A., Fleck, S., Kolb, T., Chmielewski, J. K., Yang, W., & Blasiak, W. (2014). Gasification "
    "characteristics of hydrothermal carbonized biomass in an updraft pilot-scale gasifier. *Energy & Fuels, "
    "28*(3), 1992–2002. https://doi.org/10.1021/ef402342e",
    "Hwang, C.-L., & Yoon, K. (1981). *Multiple attribute decision making: Methods and applications. A "
    "state-of-the-art survey* (Lecture Notes in Economics and Mathematical Systems, Vol. 186). Springer. "
    "https://doi.org/10.1007/978-3-642-48318-9",
    "International Organization for Standardization. (2006a). *Environmental management — Life cycle assessment — "
    "Principles and framework* (ISO Standard No. 14040:2006). https://www.iso.org/standard/37456.html",
    "International Organization for Standardization. (2006b). *Environmental management — Life cycle assessment — "
    "Requirements and guidelines* (ISO Standard No. 14044:2006). https://www.iso.org/standard/38498.html",
    "IPCC. (2006). *2006 IPCC guidelines for national greenhouse gas inventories, Volume 2: Energy* (Cap. 2, Tabla 2.2). "
    "IGES. https://www.ipcc-nggip.iges.or.jp/public/2006gl/vol2.html",
    "Jeder, A., Sanchez-Sanchez, A., Gadonneix, P., Masson, E., Ouederni, A., Celzard, A., & Fierro, V. (2018). The severity "
    "factor as a useful tool for producing hydrochars and derived carbon materials. *Environmental Science and "
    "Pollution Research, 25*(2), 1497–1507. https://doi.org/10.1007/s11356-017-0366-7",
    "Kulkarni, A., Baker, R., Abdoulmomine, N., Adhikari, S., & Bhavnani, S. (2016). Experimental study of "
    "torrefied pine as a gasification fuel using a bubbling fluidized bed gasifier. *Renewable Energy, 93*, "
    "460–468. https://doi.org/10.1016/j.renene.2016.03.006",
    "Leiva-González, J., Araya, C., Palacios, J., Vargas, S., Cubillos, F., Diaz-Robles, L., & Vallejo, F. (2025). "
    "Multi-objective optimization using life cycle assessment for biomass utilization in hydrothermal "
    "carbonization and gasification. *Clean Energy Science and Technology, 3*(4), Article 493. "
    "https://doi.org/10.18686/cest493",
    "Lombardi, L., Tuci, F., Śliz, M., Czerwińska, K., Fabrizi, S., & Wilk, M. (2023). Life cycle assessment of the "
    "hydrothermal carbonization process applied to the wet fraction mechanically separated from municipal mixed "
    "waste. *Waste Management, 166*, 181–193. https://doi.org/10.1016/j.wasman.2023.04.043",
    "Medina-Martos, E., Istrate, I.-R., Villamil, J. A., Gálvez-Martos, J.-L., Dufour, J., & Mohedano, A. F. (2020). "
    "Techno-economic and life cycle assessment of an integrated hydrothermal carbonization system for sewage sludge. "
    "*Journal of Cleaner Production, 277*, 122930. https://doi.org/10.1016/j.jclepro.2020.122930",
    "Mendecka, B., Lombardi, L., Micali, F., & De Risi, A. (2020). Energy recovery from olive pomace by hydrothermal "
    "carbonization on hypothetical industrial scale: A LCA perspective. *Waste and Biomass Valorization, 11*(10), "
    "5503–5519. https://doi.org/10.1007/s12649-020-01212-0",
    "Overend, R. P., & Chornet, E. (1987). Fractionation of lignocellulosics by steam-aqueous pretreatments. "
    "*Philosophical Transactions of the Royal Society of London. Series A, Mathematical and Physical Sciences, "
    "321*(1561), 523–536. https://doi.org/10.1098/rsta.1987.0029",
    "Pandey, B., Prajapati, Y. K., & Sheth, P. N. (2019). Recent progress in thermochemical techniques to produce "
    "hydrogen gas from biomass: A state of the art review. *International Journal of Hydrogen Energy, 44*(47), "
    "25384–25415. https://doi.org/10.1016/j.ijhydene.2019.08.031",
    "Landázuri, A. C., Prócel, L. M., Caisaluisa, O., Beltrán, K., Holguín, E., Yépez, S., Orejuela-Escobar, L. M., "
    "Guerrero, V. H., Herrera, N., & Taco, R. (2023). Valorization of ripe banana peels and cocoa pod husk hydrochars "
    "as green sustainable \u201clow loss\u201d dielectric materials. *Journal of Cleaner Production, 426*, 139044. "
    "https://doi.org/10.1016/j.jclepro.2023.139044",
    "Peters, M. S., & Timmerhaus, K. D. (1991). *Plant design and economics for chemical engineers* (4th ed.). "
    "McGraw-Hill.",
    "Peters, M. S., Timmerhaus, K. D., & West, R. E. (2003). *Plant design and economics for chemical engineers* "
    "(5th ed.). McGraw-Hill.",
    "Spearman, C. (1904). The proof and measurement of association between two things. *The American Journal of "
    "Psychology, 15*(1), 72–101. https://doi.org/10.2307/1412159",
    "Susanti, R. F., Wiratmadja, R. G. R., Kristianto, H., Arie, A. A., & Nugroho, A. (2022). Synthesis of high "
    "surface area activated carbon derived from cocoa pods husk by hydrothermal carbonization and chemical "
    "activation using zinc chloride as activating agent. *Materials Today: Proceedings, 63*(Suppl. 1), S55–S60. "
    "https://doi.org/10.1016/j.matpr.2022.01.042",
    "Taskhiri, M. S., Jeswani, H., Geldermann, J., & Azapagic, A. (2019). Optimising cascaded utilisation of wood "
    "resources considering economic and environmental aspects. *Computers & Chemical Engineering, 124*, 302–316. "
    "https://doi.org/10.1016/j.compchemeng.2019.01.004",
    "Towler, G., & Sinnott, R. (2022). Capital cost estimating. In *Chemical engineering design: Principles, "
    "practice and economics of plant and process design* (3rd ed., pp. 239–278). Butterworth-Heinemann. "
    "https://doi.org/10.1016/b978-0-12-821179-3.00007-8",
    "Urbanowska, A., Kabsch-Korbutowicz, M., Wnukowski, M., Seruga, P., Baranowski, M., Pawlak-Kruczek, H., "
    "Serafin-Tkaczuk, M., Krochmalny, K., & Niedźwiecki, Ł. (2020). Treatment of liquid by-products of hydrothermal carbonization (HTC) of agricultural "
    "digestate using membrane separation. *Energies, 13*(1), 262. https://doi.org/10.3390/en13010262",
    "Umeda, K., Nakamura, S., Lu, D., & Yoshikawa, K. (2019). Biomass gasification employing low-temperature "
    "carbonization pretreatment for tar reduction. *Biomass and Bioenergy, 126*, 142–149. "
    "https://doi.org/10.1016/j.biombioe.2019.05.002",
    "National Renewable Energy Laboratory. (2026). *U.S. Life Cycle Inventory Database* (USLCI_Database_Public, "
    "Federal LCA Commons) [Data set]. https://www.lcacommons.gov/lca-collaboration/National_Renewable_Energy_Laboratory/USLCI_Database_Public",
    "Khutal, H., Kirchner-Ortiz, K. M., Blackhurst, M., Willems, N., Matthews, H. S., Rai, S., Yanai, G., Chivukula, K., "
    "Jamieson, M., & Skone, T. J. (2024). *Life cycle analysis of natural gas extraction and power generation: U.S. 2020 "
    "emissions profile* (DOE/NETL). National Energy Technology Laboratory. https://doi.org/10.2172/2481535",
    "U.S. Environmental Protection Agency. (1998). *Compilation of air pollutant emission factors (AP-42), Volume I, "
    "Section 1.4: Natural gas combustion* (editorial revision, October 2026). "
    "https://www.epa.gov/air-emissions-factors-and-quantification/ap-42-compilation-air-emissions-factors-stationary-sources",
    "U.S. Environmental Protection Agency. (2003). *Compilation of air pollutant emission factors (AP-42), Volume I, "
    "Section 1.6: Wood residue combustion in boilers*. https://www.epa.gov/air-emissions-factors-and-quantification/ap-42-compilation-air-emissions-factors-stationary-sources",
    "U.S. Environmental Protection Agency. (2022). *Tool for the Reduction and Assessment of Chemical and other "
    "Environmental Impacts (TRACI), version 2.2* [Data set]. "
    "https://www.epa.gov/chemical-research/tool-reduction-and-assessment-chemicals-and-other-environmental-impacts-traci",
    "Vallejo, F., Díaz-Robles, L. A., Vega, R., & Cubillos, F. (2020). A novel approach for prediction of mass yield "
    "and higher calorific value of hydrothermal carbonization by a robust multilinear model and regression trees. "
    "*Journal of the Energy Institute, 93*, 1755–1762. https://doi.org/10.1016/j.joei.2020.03.006",
    "Wagner, W., & Pruß, A. (2002). The IAPWS formulation 1995 for the thermodynamic properties of ordinary water "
    "substance for general and scientific use. *Journal of Physical and Chemical Reference Data, 31*(2), 387–535. "
    "https://doi.org/10.1063/1.1461829",
    "Zeng, M., Ge, Z., Ma, Y., Zha, Z., & Zhang, H. (2021). On-line analysis of the correlation between gasification "
    "characteristics and microstructure of woody biowaste after hydrothermal carbonization. *Bioresource Technology, "
    "342*, 126009. https://doi.org/10.1016/j.biortech.2021.126009",
]


# Tabla S2: ecuaciones del modelo y su origen. «Published»: se usa como la publica la fuente; «Adapted»: forma
# publicada con cambios propios; «This study»: forma funcional propia (se nombra la literatura en que se basa o con
# la que se contrastó); «Balance»: balance de masa o energía, estequiometría o definición, sin fuente.
EQUATIONS = [
    ("Feedstock", "HHV = 0.3491 C + 1.1783 H + 0.1005 S − 0.1034 O − 0.0151 N − 0.0211 A",
     "Higher heating value (MJ/kg, dry basis) when no calorimetry is available; elemental and ash contents in % dry basis",
     "Published", "Channiwala and Parikh (2002)"),
    ("HTC", "log R₀ = log₁₀[t · exp((T − 100)/14.75)]", "Severity factor; t in min, T in °C",
     "Published", "Overend and Chornet (1987), applied to HTC as in Jeder et al. (2018)"),
    ("HTC", "Y_daf = y∞ + (y₀ − y∞) · exp[−k_y (log R₀ − 3)]",
     "Single-pass organic hydrochar yield (dry, ash-free basis) as a function of severity; water recirculation "
     "acts only through the re-absorption term r · k_acc (an optional + b_r · r term is off by default)",
     "This study", "Functional form proposed in this study; its slope with log R₀ (8–10 points per unit) agrees with the regression "
     "of Vallejo et al. (2020; 9.24), while its level is about 12 points lower. Coefficients are indicative, except "
     "y∞ of cocoa pod husk (0.57), fitted to Landázuri et al. (2023) and Susanti et al. (2022)"),
    ("HTC", "g = g₀ + g₁ (log R₀ − 3)", "HTC gas yield (CO₂, kg/kg daf)",
     "This study", "Functional form proposed in this study; coefficients are indicative"),
    ("HTC", "L = 1 − Y_daf − g", "Dissolved organics (kg/kg daf)", "Balance", "Mass balance"),
    ("HTC", "ED = 1 + d₁ (1 − Y_daf)^d₂;  HHV_char = ED · HHV_daf;  EY = Y_daf · ED",
     "Energy densification, hydrochar heating value and energy yield",
     "This study", "Functional form proposed in this study; d₁ calibrated with the energy densification measured by Urbanowska "
     "et al. (2020) and Mendecka et al. (2020), with leave-one-study-out cross-validation"),
    ("HTC", "C_char = min(C_max, C_daf · ED);  H_char = f_H · H_daf;  N and S retained = n_ret, s_ret",
     "Elemental partition into the hydrochar; the rest of each element goes to the liquid, by difference",
     "This study", "Assumption of this study; retention factors are indicative"),
    ("HTC", "COD = 32 (x_C/12 + x_H/4 − x_O/32 − 3 x_N/56) + 1.5 x_S",
     "Theoretical COD of the dissolved organics (kg O₂/kg; N as NH₃, S as SO₄²⁻)", "Balance", "Oxidation stoichiometry"),
    ("HTC", "E_feed + ΔH_r = E_char + E_liq", "Energy of the dissolved organics, by difference", "Balance",
     "Energy balance; its implicit HHV is checked against Channiwala and Parikh (2002)"),
    ("HTC", "p = f_p · p_sat(T)", "Reactor pressure", "Adapted",
     "p_sat from the IAPWS formulation (Wagner and Pruß, 2002); the 10 % margin f_p is an assumption of this study"),
    ("Heat", "Q_s = (m_w cp_w + m_ds cp_b)(T − T₀)", "Sensible heat of the slurry", "Balance", "Energy balance"),
    ("Heat", "NTU = ε/(1 − ε);  A_HX = NTU · C_min/U;  (1 − ε)(T − T₀) ≥ ΔT_min",
     "Balanced counter-current feed/product heat exchanger and minimum approach", "Balance",
     "Effectiveness–NTU relation for balanced counter-flow exchangers"),
    ("Heat", "Q_loss = f_loss · Q_s · (t/30);  Q_htc = (1 − ε) Q_s + Q_loss",
     "Reactor heat losses and net HTC heat", "This study", "Assumption of this study; f_loss is an indicative engineering value"),
    ("Heat", "M_f = m_lo + (m_hi − m_lo) · exp[−k_f (log R₀ − 3)]",
     "Moisture of the filter cake as a function of severity", "This study",
     "Functional form proposed in this study, based qualitatively on the better dewaterability of hydrochar at higher severity "
     "(Funke and Ziegler, 2010); coefficients are indicative"),
    ("Heat", "Q_dry = m_evap · h_fg/η_dry;  W_p = (m_slurry/ρ)(p − p₀)/η_p", "Drying heat and high-pressure pump work",
     "Balance", "Energy balance"),
    ("Gasification", "A_st = 11.53 C + 34.34 (H − O/8) + 4.32 S",
     "Stoichiometric air (kg/kg hydrochar; mass fractions); gasifier air = ER · A_st", "Balance",
     "Combustion stoichiometry"),
    ("Gasification", "CGE = CGE₀ + c_ED (ED − 1), bounded to [CGE_min, CGE_max];  E_syn = CGE · E_char",
     "Cold-gas efficiency as a function of hydrochar quality", "This study",
     "Functional form proposed in this study; CGE₀ and the ceiling from air gasification in autothermal gasifiers (Cerone et "
     "al., 2016; Cerone and Zimbardi, 2018; Carmo-Calado et al., 2023); c_ED = 0 by default, since no carbonized "
     "solid beats its raw biomass with air (Gunarathne et al., 2014; Umeda et al., 2019; Kulkarni et al., 2016); "
     "positive slopes only with "
     "steam and external heat (Zeng et al., 2021)"),
    ("Gasification", "Q_steam = η_b · E_syn", "Steam raised in the boiler", "Balance", "Energy balance; η_b is indicative"),
    ("Gasification", "SO₂ = 2 S (1 − s_capt);  NOx = (46/14) N · f_NOx",
     "Combustion emissions of SO₂ and NOx (as NO₂)", "Balance", "Stoichiometry; f_NOx is an indicative engineering value"),
    ("Gasification", "CH₄, N₂O = EF · E_syn;  PM2.5, CO = EF · E_char", "Other combustion emissions", "Published",
     "Emission factors from IPCC (2006) for CH₄ and N₂O and from U.S. EPA (2003, AP-42 §1.6) for PM2.5 and CO"),
    ("Effluent", "DOC = L · m_daf · (1 − r · k_acc)", "Organic load of the purge with water recirculation", "This study",
     "Assumption of this study; k_acc is indicative"),
    ("Effluent", "f(η) = ln[1/(1 − η)] / ln[1/(1 − η_ref)]",
     "Electricity, reagents and plant size of effluent treatment relative to the reference efficiency η_ref",
     "This study", "Functional form proposed in this study; reference electricity contrasted with the reverse osmosis of Lombardi et al. "
     "(2023) as a lower bound"),
    ("LCA", "I_k = Σ_j m_j · CF_j,k", "Impact in category k from emissions m_j", "Published",
     "TRACI 2.1/2.2 characterization factors (Bare, 2012; U.S. Environmental Protection Agency, 2022)"),
    ("LCA", "CF_mix = Σ f_i · CF_i (acids, furans, phenolics)", "Freshwater ecotoxicity of the residual organics",
     "Adapted", "USEtox factors of TRACI 2.2 (U.S. Environmental Protection Agency, 2022); speciation informed by "
     "Urbanowska et al. (2020) and Corvalán et al. (2021)"),
    ("LCA", "t·km = m · τ · d", "Transport activity (one way, with tortuosity τ)", "Adapted",
     "τ from Golecha and Gan (2016, Table 2), kept constant"),
    ("LCCA", "c_tr = FC + β · τ · d · k_rt", "Feedstock transport cost (USD/t)", "Adapted",
     "Golecha and Gan (2016, Table 2 and Eq. 23); this study adds the fixed cost FC, a constant τ and the round-trip "
     "factor k_rt"),
    ("LCCA", "C = C_ref (S/S_ref)ⁿ", "Equipment capital cost by scaling", "Published", "Peters and Timmerhaus (1991)"),
    ("LCCA", "CRF = i(1 + i)ⁿ/[(1 + i)ⁿ − 1]", "Capital recovery factor", "Published", "Peters and Timmerhaus (1991)"),
    ("LCCA", "O&M = f_m · CAPEX;  labor = N_w · c_w / production", "Maintenance and labor", "Published",
     "f_m from Medina-Martos et al. (2020); labor is a definition"),
    ("Decision", "C*_i = d⁻_i / (d⁺_i + d⁻_i), vector normalization", "TOPSIS closeness to the ideal solution",
     "Published", "Hwang and Yoon (1981)"),
]

EQUATIONS_NOTE = ("Origin: Published, used as given in the source; Adapted, published form with the changes stated; "
                  "This study, functional form proposed by the authors, with the literature it is "
                  "based on or contrasted with; Balance, mass or energy balance, stoichiometry or definition. "
                  "Parameter values and their sources are in Tables ⟦T:feed⟧, ⟦T:keypar⟧ and ⟦S:params⟧.")


# ---------------------------------------------------------------------------------------------------------
# Formato de cifras
# ---------------------------------------------------------------------------------------------------------
def n(x, sig=4):
    """Cifra con `sig` cifras significativas, sin notación científica salvo magnitudes extremas."""
    if x is None or (isinstance(x, float) and not np.isfinite(x)):
        return "n.d."
    x = float(x)
    if x == 0:
        return "0"
    if abs(x) >= 1e5 or abs(x) < 1e-3:
        return f"{x:.{max(sig - 1, 1)}e}"
    digits = max(sig - int(np.floor(np.log10(abs(x)))) - 1, 0)
    return f"{x:.{digits}f}"


def nv(x, sig=4):
    """Valor de un parámetro de entrada: como n(), sin ceros finales que sugieran una precisión que el dato no tiene."""
    s = n(x, sig)
    if "." in s and "e" not in s:
        s = s.rstrip("0").rstrip(".")
    return s


def _fu(R):
    """Unidad funcional en inglés, para tablas y figuras («t dry feedstock»)."""
    return plotting.fu_label(R["fu"])


_FU_ES = {"1 t dry": "t MS", "1 t wet": "t MH", "1 h": "h"}


def _fu_es(R):
    """Abreviatura de la unidad funcional en el texto en español («t MS»); se define una vez en Métodos 2.1."""
    return _FU_ES.get(R["fu"], R["fu"])


def _obj2(R):
    return catalog.CATEGORY_INFO[R["obj2"]]


# ---------------------------------------------------------------------------------------------------------
# Numeración de tablas, figuras y notas por orden de primera cita. El texto cita con marcas ⟦T:clave⟧ (tabla del
# texto principal), ⟦F:clave⟧ (figura), ⟦S:clave⟧ (tabla suplementaria) y ⟦N:clave⟧ (nota suplementaria); la palabra
# («Tabla», «Table», «Nota») la escribe el propio texto. numbering() recorre Métodos, Resultados y Discusión del
# borrador y después el texto del material suplementario y asigna los números en el orden en que aparece cada marca.
# ---------------------------------------------------------------------------------------------------------
_TOKEN = re.compile(r"⟦([TFSN]):(\w+)⟧")


def _main_sections(R):
    """Secciones con texto del borrador que pueden citar tablas y figuras, en su orden."""
    return _methods(R) + _results(R) + [_limitations(R)]


def numbering(R):
    """{(tipo, clave): número} por orden de primera cita (borrador primero, luego el material suplementario). Las
    tablas o notas presentes que nadie cita reciben los números siguientes, en el orden de SUPP_ORDER."""
    if R.get("_numbering") is not None:
        return R["_numbering"]
    texts = [t for _, ps in _main_sections(R) for t in ps]
    texts += [t for _, ps, _ in _supp_blocks(R) for t in ps]
    mp, cnt, order = {}, {"T": 0, "F": 0, "S": 0, "N": 0}, []

    def add(kind, key):
        if (kind, key) not in mp:
            cnt[kind] += 1
            mp[(kind, key)] = cnt[kind]
            order.append((kind, key))
    for t in texts:
        for m in _TOKEN.finditer(t):
            add(m.group(1), m.group(2))
    for _, _, keys in _supp_blocks(R):
        for kind, key in keys:
            add(kind, key)
    R["_numbering"], R["_numbering_order"] = mp, order
    return mp


def _num(R, text):
    """Sustituye las marcas ⟦·⟧ por su número («S» delante en el material suplementario)."""
    if not text or "⟦" not in str(text):
        return text
    mp = numbering(R)

    def rep(m):
        k = (m.group(1), m.group(2))
        if k not in mp:
            raise KeyError(f"cita sin destino: {m.group(0)}")
        return ("S" if k[0] in "SN" else "") + str(mp[k])
    return _TOKEN.sub(rep, str(text))


def _dominant(R, cat):
    st = R["comp"]["stage_FU"][cat]
    tot = sum(max(v, 0.0) for v in st.values())
    s = max(st, key=lambda k: st[k])
    return s, (100.0 * st[s] / tot if tot > 0 else 0.0)


def _nsga_defaults():
    sig = inspect.signature(optimizer.nsga2).parameters
    return {k: sig[k].default for k in ("eta_c", "eta_m", "pc", "pm") if k in sig}


def _case(R):
    """Caso de validación de la corrida (dict de cases.CASES) o None."""
    return cases.CASES.get(R["cfg"].get("case_id") or "")


def _prov(R):
    case = _case(R)
    return {p["key"]: p for p in case["provenance"]} if case else {}


def _src(R, key, default):
    """Fuente de un parámetro: la procedencia del caso si existe (en inglés, para las tablas)."""
    pv = _prov(R).get(key)
    if not pv:
        return default
    short = _case(R)["short"]
    mod = " (case value; may have been modified)" if R["validation"]["modified"] else ""
    if pv["origin"] == "article":
        return f"{short}, {pv['source']}{mod}"
    return f"Assumption of this study (not reported by {short}){mod}"


# ---------------------------------------------------------------------------------------------------------
# Tablas (inglés). Cada tabla: {"title", "columns", "rows"}
# ---------------------------------------------------------------------------------------------------------
# Base de los datos de cada parámetro en la Tabla S1: categorías neutras de calidad de datos para el lector. El estado
# de verificación de cada fuente (verificado, pendiente...) es un registro interno (registro_interno.docx, que se exporta
# aparte del paquete), no va al manuscrito ni al material suplementario.
PENDING = "Engineering estimate"
BASIS = {"measured": "Feedstock-specific measurement", "calibrated": "Calibrated to published data",
         "verified": "Primary published data", "calculated": "Derived from published data",
         "literature": "Literature analogue", "indicative": "Engineering estimate", "convention": "Model setting",
         "physical": "Physical property", "assumption": "Case-study assumption", "project": "Project data"}
_BASIS_DEF = {"measured": "measured on this feedstock", "calibrated": "fitted to published measurements",
              "verified": "taken from an official statistic, tariff, standard or primary publication",
              "calculated": "computed in this study from published inventories and official statistics with the "
                            "method described in the Methods",
              "literature": "a value reported for comparable systems or feedstocks",
              "indicative": "an engineering value adopted in this study",
              "convention": "a modelling choice or reference state", "physical": "a property of water or air",
              "assumption": "plant data of the reference case (Methods)", "project": "a value supplied for this project"}
BASIS_NOTE = ("Data basis: " + "; ".join(f"«{BASIS[k]}», {v}" for k, v in _BASIS_DEF.items())
              + ". Values marked as uncertain are propagated in the Monte Carlo analysis.")


def _basis_cats(labels, exclude=()):
    """Categorías de «Data basis» (claves de BASIS) que aparecen en las etiquetas, en el orden de _BASIS_DEF."""
    labels = [str(x) for x in labels]
    return [k for k in _BASIS_DEF if k not in exclude
            and any(BASIS[k] in x or BASIS[k].lower() in x for x in labels)]


def _basis_note(labels, lead="Data basis: ", tail=" Values marked as uncertain are propagated in the Monte Carlo "
                                                     "analysis."):
    """Leyenda de la columna «Data basis» con solo las categorías que aparecen en la tabla."""
    used = labels if isinstance(labels, tuple) else _basis_cats(labels)
    if not used:
        return ""
    return lead + "; ".join(f"«{BASIS[k]}», {_BASIS_DEF[k]}" for k in used) + "." + tail


def _basis(status):
    return BASIS.get(status, BASIS["indicative"])


USER = "Project data"
# Datos de proyecto y opciones de escenario que no se cambiaron: se declaran como supuestos, no como datos del usuario
ASSUMED = "Case-study assumption (Methods 2.1)"
DEFAULT_SETTING = "Base-case setting (Methods 2.5)"
DEFAULT_RANGE = "Decision-variable range explored by NSGA-II (Methods 2.9)"


def _default_at(path):
    """Valor por defecto de una clave de configuración (catalog.DEFAULTS) o None."""
    v = catalog.DEFAULTS
    for k in path.split("."):
        if not isinstance(v, dict) or k not in v:
            return None
        v = v[k]
    return v


def _same(a, b):
    if isinstance(a, (list, tuple)) and isinstance(b, (list, tuple)):
        return len(a) == len(b) and all(_same(x, y) for x, y in zip(a, b))
    if isinstance(a, (bool, str)) or isinstance(b, (bool, str)) or a is None or b is None:
        return a == b
    return abs(float(a) - float(b)) <= 1e-9 * max(1.0, abs(float(b)))


def _user_or(value, path, label):
    """«Set by the user» solo si el valor difiere del de por defecto; si no, la etiqueta del supuesto."""
    d = _default_at(path)
    return label if d is not None and _same(value, d) else USER


def _clean_src(text):
    """Quita de una fuente las marcas internas de trabajo del catálogo (no van al manuscrito)."""
    t = str(text)
    for mark in (" [" + catalog.STATUS_LABELS["indicative"] + "]", " " + catalog.PENDING, catalog.PENDING):
        t = t.replace(mark, "")
    return _no_paths(t).strip()


_DOC_PATH = re.compile(
    r"(?:docs/[\w/.\-]+\.(?:md|csv)(?:\s+y\s+[\w.\-]+\.md)?|\b[A-Z_]+\.md|\b\d{2}_[\w\-]+\.md|circula/[\w.]+\.py)(?:\s*§\s*\d+(?:\.\d+)*(?:bis)?)?")


# El manuscrito describe el modelo, no la herramienta: el nombre del software solo aparece en Métodos (una vez), en
# «Disponibilidad de datos y código», en la declaración de herramientas y en la nota del borrador. Las fuentes del
# catálogo, que también lee la aplicación, nombran a CIRCULA; aquí se reescriben al generar el documento.
_NEUTRAL = [
    (r"Forma funcional supuesta por CIRCULA", "Forma funcional supuesta en este estudio"),
    (r"\(supuesto de CIRCULA v0\.1\)", "(supuesto de este estudio)"),
    (r"\(CIRCULA v0\.1 assumption\)", "(assumption of this study)"),
    (r"criterio de CIRCULA", "criterio del modelo"), (r"CIRCULA criterion", "model criterion"),
    (r"generic CIRCULA (collection radius|procurement cost)", r"generic \1 of the model"),
    (r"(radio|costo) de acopio genérico de CIRCULA", r"\1 de acopio genérico del modelo"),
    (r"(?:(?<=[.:] )|^)El valor de CIRCULA", "El valor de este estudio"),
    (r"(?:(?<=[.:] )|^)CIRCULA (\w)", lambda m: "El modelo " + m.group(1)),
    (r"(?:valor|escala y presión|caso del cacao) de CIRCULA",
     lambda m: m.group(0).replace(" de CIRCULA", " de este estudio")),
    (r"instalados en CIRCULA", "instalados en este estudio"),
    (r"\bde CIRCULA\b", "del modelo"), (r"\ben CIRCULA\b", "en el modelo"),
    (r"\b(?:of|by) CIRCULA\b", lambda m: m.group(0).split()[0] + " the model"),
    (r"\bCIRCULA\b", "el modelo"),
]
_NEUTRAL = [(re.compile(a), b) for a, b in _NEUTRAL]
_KEEP_NAME = re.compile(r"CIRCULA v\d+\.\d+\.\d+|github\.com/\S*CIRCULA|CIRCULA_material|CIRCULA \(v")


def _neutral(text):
    """Quita el nombre del software del texto del manuscrito (ver _NEUTRAL), salvo donde se cita la versión."""
    if "CIRCULA" not in text:
        return text
    out, last = [], 0
    for m in list(_KEEP_NAME.finditer(text)) + [None]:
        piece = text[last:m.start() if m else len(text)]
        for rx, rp in _NEUTRAL:
            piece = rx.sub(rp, piece)
        out.append(piece)
        if m:
            out.append(m.group(0))
            last = m.end()
    return "".join(out)


def _scrub_doc(doc):
    """Aplica _no_paths y _neutral a todo el texto del documento (párrafos y celdas), run a run."""
    def paras(container):
        for para in container.paragraphs:
            yield para
        for t in container.tables:
            for row in t.rows:
                for cell in row.cells:
                    yield from paras(cell)
    for para in paras(doc):
        for run in para.runs:
            if _DOC_PATH.search(run.text):
                run.text = _no_paths(run.text)
            if "CIRCULA" in run.text:
                run.text = _neutral(run.text)


def _no_paths(text):
    """Sustituye las rutas de la documentación interna del repositorio (docs/...) por una referencia legible: el
    manuscrito no debe remitir a archivos del repositorio, sino a la documentación del software publicada con él."""
    t = _DOC_PATH.sub(SOFTWARE_DOC, str(text))
    return re.sub(re.escape(SOFTWARE_DOC) + r"(?:(?:\s*[,;]\s*|\s+y\s+)" + re.escape(SOFTWARE_DOC) + r")+",
                  SOFTWARE_DOC, t)
SOFTWARE_DOC = "model documentation"
TABLE_S1_MC_NOTE = ("Monte Carlo range: minimum – maximum of the triangular distribution sampled for the parameter "
                    "(mode = tabulated value; half-width = ± fraction of the value given in brackets); «fixed»: the "
                    "parameter is not varied. ρ: Spearman rank correlation between the sampled parameter and each "
                    "objective at the TOPSIS compromise; the larger |ρ|, the more the parameter drives the result. "
                    "– : not applicable.")
_NO_MC = ["–", "–", "–"]


def _mc_cols(R, k):
    """Rango triangular del Monte Carlo y ρ de Spearman (LCC, objetivo 2) de un parámetro para la Tabla S1."""
    mc = R.get("mc")
    if not mc:
        return list(_NO_MC)
    pm, sens = mc.get("pm") or {}, R.get("sens")
    if k not in pm:
        return ["fixed", "–", "–"]
    v, f = float(R["p"][k]), float(pm[k])
    lo, hi = sorted((v - abs(v) * f, v + abs(v) * f))
    rng = "fixed" if f == 0 or v == 0 else f"{n(lo)} – {n(hi)} (±{100 * f:.3g} %)"
    rho = (lambda c: rho_txt(sens.loc[k, c]) if sens is not None and k in sens.index and c in sens.columns else "–")
    return [rng, rho("LCC"), rho(R["obj2"])]


def rho_txt(v):
    """ρ de Spearman para las tablas: dos decimales si |ρ| ≥ 0.1 y dos cifras significativas si es menor (−0.0017,
    0.015), para no confundir un efecto pequeño con signo con uno nulo; «0» solo si es exactamente cero."""
    v = float(v)
    if v == 0 or not math.isfinite(v):
        return "0" if v == 0 else "–"
    if abs(v) >= 0.1:
        return f"{v:.2f}"
    d = 1 - math.floor(math.log10(abs(v)))
    t = f"{v:.{d}f}"
    if abs(float(t)) >= 0.1:          # el redondeo llevó a 0.10
        return f"{v:.2f}"
    return t


_CITE = re.compile(r"((?:(?:GAD Municipal|Concejo Metropolitano) de [A-ZÁÉÍÓÚ][\w'’-]+(?: [A-ZÁÉÍÓÚ][\w'’-]+)*|"
                   r"[A-ZÁÉÍÓÚ][\w'’-]+(?:[ -][A-ZÁÉÍÓÚ][\w'’-]+)*|U\.S\. EPA|IPCC|Ministerio de Ambiente y Energía)"
                   r"(?: et al\.| (?:y|and|&) [A-ZÁÉÍÓÚ][\w'’-]+)?(?:, | \()(?:19|20)\d\d[a-z]?\)?)")


_REF_ALIAS = {"Agencia de Regulación y Control de Electricidad": "ARCONEL",
              "Operador Nacional de Electricidad CENACE": "CENACE",
              "International Organization for Standardization": "ISO",
              "Ministerio de Ambiente y Energía": "Ministerio de Ambiente y Energía",
              "U.S. Environmental Protection Agency": "Environmental Protection Agency"}


# Autores institucionales con más de una entrada: la cita debe llevar también el año (2026a, 2026b)
_ALIAS_WITH_YEAR = ("ARCONEL", "CENACE")


def _ref_key(ref):
    """Autor (o institución) y año de una entrada de Referencias, para buscar su cita en el texto."""
    for k, a in _REF_ALIAS.items():
        if ref.startswith(k):
            yr = re.match(re.escape(k) + r"\. \(((?:19|20)\d\d[a-z]?)\)", ref)
            return a, (yr.group(1) if yr and a in _ALIAS_WITH_YEAR else None)
    m = re.match(r"([^,.(]+?)(?:,| et al\.| and | y | \(|\.)", ref)
    yr = re.search(r"\((?:19|20)\d\d", ref)
    return (m.group(1).strip() if m else ref[:20]), (yr.group(0)[1:] if yr else None)


def _cited(ref, text):
    """True si el texto cita la entrada: su autor seguido de su año en la misma línea."""
    key, yr = _ref_key(ref)
    pat = re.escape(key) + (r"[^\n]{0,120}?" + yr if yr else "")
    return re.search(r"(?<![\w-])" + pat, text) is not None


def _doc_text(doc):
    """Texto de los párrafos y las tablas de un documento, para comprobar qué referencias cita."""
    return "\n".join([p.text for p in doc.paragraphs]
                     + [c.text for t in doc.tables for r in t.rows for c in r.cells])


def _reference_list(R, tables, extra=()):
    """Todas las entradas candidatas de Referencias (fijas, del caso y de las citas de las tablas), ordenadas.
    Cada documento lista solo las que cita (``_cited``)."""
    refs = list(REFERENCES)
    case = _case(R)
    if not case:
        reg = catalog.regional_supply(R["cfg"])
        extra_reg = list(reg["refs"]) if reg and any(r.get("regional") for r in (R.get("scale") or [])) else []
        refs = sorted(refs + CASE_REFERENCES + extra_reg, key=lambda t: t.lower())
    if case and case["doi"].lower() not in " ".join(refs).lower():
        refs = sorted(refs + [case["citation"]], key=lambda t: t.lower())
    return sorted(refs + _table_references(R, tables, refs, extra), key=lambda t: t.lower())


def _table_references(R, tables, known, extra=()):
    """Entradas de Referencias para las citas cortas de las Tablas 1 y 2 que no están en ``known``: autor-año y los
    datos de publicación (revista, DOI o título) que trae la fuente del catálogo; si ninguna aparición los trae, la
    entrada queda marcada como pendiente."""
    full = list(tables["table1_feedstock_process"].get("sources_full", []))
    full += list(tables["table2_key_parameters"].get("sources_full", []))
    full.append(R["feedstock"]["source"])
    full += list(extra)
    known_txt = "\n".join(known)
    best, order = {}, []
    for text in map(str, full):
        for m in _CITE.finditer(text):
            if text[max(0, m.start() - 2):m.start()] == ", ":    # cola de una lista de autores
                continue
            c = m.group(1)
            if re.match(r"(?:U\.S\. EPA|Environmental Protection Agency)", c):   # misma entidad que «U.S. Environmental Protection Agency»
                c = re.sub(r"^(?:U\.S\. EPA|Environmental Protection Agency)", "U.S. Environmental Protection Agency", c)
                au = "U.S. Environmental Protection Agency"
            else:
                au = re.split(r"[ ,(]", c)[0]
            yr = re.search(r"(?:19|20)\d\d[a-z]?", c).group(0)
            key = (au, yr)
            if re.search(rf"(?:^|\n){re.escape(au)}[^\n]*?\({yr}", known_txt):
                continue
            if any(a == au and re.search(rf"(?:^|\n){re.escape(k)}[^\n]*?\({yr}", known_txt)
                   for k, a in _REF_ALIAS.items()):    # entrada completa con otro primer autor (alias)
                continue
            frag = re.split(r";| Tabla| Table| Cuadro| Ec\.| Fig\.| p\. \d|: | \(pp?\.| — ", text[m.end():m.end() + 240])[0]
            d = re.search(r"doi:\s*\S+?(?=[),;]?(?:\s|$))", frag)
            if d:
                frag = frag[:d.end()]
            titled = frag.startswith(". ")
            frag = frag.strip(" ,.)")
            name = re.sub(r",? \(?((?:19|20)\d\d[a-z]?)\)?$", r" (\1)", c).replace(" y ", " and ")
            if not re.search(r" et al\.| and | & ", name):     # autor institucional (APA: «Entidad. (año).»)
                name = re.sub(r" \((\d{4}[a-z]?)\)$", r". (\1)", name)
            ok = titled or bool(re.search(r"doi|\d+[:(]\d|\d+, \d+[–-]\d+|\d+, \d{4,}", frag)) or (
                len(frag) >= 6 and frag[:1].isupper())
            if key not in best:
                order.append(key)
                best[key] = None
            if ok and best[key] is None:
                best[key] = f"{name}. {frag}" + ("" if re.search(r"https?://\S+$", frag) else ".")
            elif best[key] is None:
                best.setdefault(("_name",) + key, name)
    return [best[k] or f"{best[('_name',) + k]}. [DATO PENDIENTE: datos de publicación]" for k in order]


def _conv_detail(R, o2, ob, fu):
    """Hipervolumen por semilla, punto de referencia común y extremos del frente de cada semilla."""
    c = R["convergence"]
    if not c.get("hv") or len(c["hv"]) < 2:
        return ""
    t = (f" (por semilla: {'; '.join(n(h) for h in c['hv'])}; punto de referencia común "
         f"LCC = {n(c['hv_ref'][0])} USD/{fu} y {o2} = {n(c['hv_ref'][1])} {ob['unit']}/{fu})")
    if c.get("ext"):
        e = np.asarray(c["ext"], float)
        def rng(v, u):
            if v.max() - v.min() <= 5e-4 * max(abs(v).max(), 1e-12):
                return f"es {n(v.max())} {u} en todas las corridas"
            return f"va de {n(v.min())} a {n(v.max())} {u} según la semilla"
        t += f"; el menor LCC {rng(e[:, 0], 'USD/' + fu)} y el menor {o2} {rng(e[:, 1], ob['unit'] + '/' + fu)}"
    return t


def _short_src(text):
    """Fuente abreviada para la Tabla 2: las citas autor-año que contiene, o el texto recortado."""
    t = str(text)
    if t.startswith(USER) or t.startswith("Assumption of this study") or (len(t) <= 70 and "doi" not in t.lower()):
        return t
    cites = []
    for m in _CITE.finditer(t):
        if t[max(0, m.start() - 2):m.start()] == ", ":        # cola de una lista de autores
            continue
        c = m.group(1).replace("(", "").replace(")", "").replace(",", "").replace(" y ", " and ").replace("Ambiente and Energía", "Ambiente y Energía")
        c = re.sub(r" ((?:19|20)\d\d[a-z]?)$", r" (\1)", c)
        if c not in cites:
            cites.append(c)
    if cites:
        return "; ".join(cites[:3])
    if t.startswith("Costo mínimo legal por trabajador"):
        return "Statutory minimum employer cost, 2026, calculated from the labor and social-security rates"
    if t.startswith("Case-study assumption:"):
        return "Case-study assumption"
    if t.startswith(("Precio indicativo", "Indicative price")):
        return "Generic indicative value"
    if "MODELO.md" in t:
        return "Model documentation"
    return t if len(t) <= 60 else t[:57].rsplit(" ", 1)[0] + "…"


def _share(x):
    """Porcentaje de simulaciones sin redondear a 0 o 100 cuando no lo es exactamente (99.95, no 100)."""
    x = float(x)
    if x in (0.0, 100.0):
        return n(x, 3)
    if x > 99.5 or x < 0.5:
        return f"{x:.2f}".rstrip("0").rstrip(".")
    return n(x, 3)


def _vmark(v):
    return _basis("verified" if v else "indicative")


def _gmark(verified, calculated):
    """Base de los datos de una propiedad de la red: oficial, calculada con datos publicados o estimación."""
    return _basis("verified" if verified else ("calculated" if calculated else "indicative"))


def _smark(status):
    """Base de los datos de un parámetro de catalog.PARAMS (columna «Data basis» de la Tabla S1)."""
    return _basis(status)


# Frases de una fuente del catálogo que son contrastes con otros estudios o notas de trabajo: no son la base del valor
# y van al registro interno de verificación, no a la columna de fuente. Se quita solo la frase que empieza con la marca;
# las frases siguientes de la misma fuente (otras referencias en que se basa el valor) se conservan.
_CUT_SRC = re.compile(r"^(?:Contraste|Contrast|Limitación|Limitation|Coinciden con|Coherente con|Otras plantas|"
                      r"Antes \d)\b")
_SENT = re.compile(r"(?<=[.;])\s+(?=[A-ZÁÉÍÓÚ])")
# Bases de datos sin cita autor-año en la fuente del catálogo: se citan así, junto a las demás citas del valor
_DB_SRC = (("USLCI", "National Renewable Energy Laboratory (2026)"),
           ("U.S. Life Cycle Inventory", "National Renewable Energy Laboratory (2026)"),
           ("U.S. Electricity Baseline", "National Renewable Energy Laboratory (2026)"),
           ("AP-42, sección 1.4", "U.S. Environmental Protection Agency (1998); Khutal et al. (2024)"),
           ("AP-42 §1.6 (2003)", "U.S. Environmental Protection Agency (2003)"))
_INSTITUTION = re.compile(r"^([A-ZÁÉÍÓÚ][^.()]*?(?: S\.A\.(?: E\.S\.P\.)?)?(?:, [A-ZÁÉÍÓÚ][\w ]+)?) \(((?:19|20)\d\d[a-z]?)\)\.")
# Fuentes sin cita: se resumen con esta etiqueta
_SPECIAL_SRC = (("Costo mínimo legal por trabajador", "Statutory employer cost, 2026 (labour code and social-security rates)"),
                ("Case-study assumption", "This study (case-study assumption)"),
                ("Grid uncertainty", "This study"), ("Background uncertainty", "This study"))


def _cites(t, k=None):
    """Citas autor-año de un texto, sin repetir, en el orden en que aparecen (todas, o las k primeras)."""
    out = []
    for m in _CITE.finditer(t):
        if t[max(0, m.start() - 2):m.start()] == ", ":
            continue
        c = m.group(1).replace("(", "").replace(")", "").replace(",", "").replace(" y ", " and ")
        c = c.replace("Ambiente and Energía", "Ambiente y Energía").replace("U.S. EPA", "U.S. Environmental Protection Agency")
        c = re.sub(r" ((?:19|20)\d\d[a-z]?)$", r" (\1)", c)
        if c not in out:
            out.append(c)
    return out if k is None else out[:k]


def _base_src(t):
    """Fuente sin las frases de contraste o de notas de trabajo (_CUT_SRC)."""
    return " ".join(x for x in _SENT.split(t) if not _CUT_SRC.match(x.lstrip(" (")))


def _lead_cited(t):
    """True si alguna frase anterior a la primera frase de contraste (_CUT_SRC) trae una cita."""
    for x in _SENT.split(t):
        if _CUT_SRC.match(x.lstrip(" (")):
            return False
        if _cites(x):
            return True
    return False

def _source_cell(text):
    """Columna «Source» de las tablas: todas las citas en que se basa el valor (sin contrastes ni notas de trabajo).
    Las bases de datos sin cita autor-año (USLCI, AP-42...) se nombran con su cita (_DB_SRC), junto a las demás."""
    t = _clean_src(str(text))
    if t in (USER, ASSUMED, DEFAULT_SETTING, DEFAULT_RANGE) or t.startswith(("ISO 14040", "Estimated with")):
        return t
    for key, lab in _SPECIAL_SRC:
        if key in t:
            return "; ".join([lab] + _cites(_base_src(t)))    # el supuesto y las referencias en que se apoya
    base = _base_src(t)
    # sin ninguna cita ni base de datos antes de la primera frase de contraste, el valor se apoya en las referencias
    # que cita la fuente
    own = _lead_cited(t) or any(key in base for key, _ in _DB_SRC)
    c = _cites(base) if own else _cites(t)
    for key, lab in _DB_SRC:
        if key in base:
            c += [x for x in lab.split("; ") if x not in c]
    if c:
        return "; ".join(c)
    m = _INSTITUTION.match(t)
    if m:                                        # autor institucional: «Entidad S.A. (año). Título…»
        return f"{m.group(1)} ({m.group(2)})"
    return "This study"


# Fuente de cada categoría de la red eléctrica. La fuente del catálogo describe la red entera (GWP oficial y, para las
# demás categorías, el método con que se calcularon); cada fila de las tablas cita solo el origen de su categoría. En
# Ecuador continental, AP, EP, smog y PM se calculan con los factores de las centrales ecuatorianas de Ramirez et al.
# (2019, 2020) y la producción de 2025 por tecnología; ODP y ecotoxicidad, con los factores por tecnología de USLCI
# ponderados con esa misma producción. En Galápagos, AP, EP, smog y ODP vienen de los motores de Ramirez et al. (2019)
# y la ecotoxicidad de USLCI; PM es un valor escalado sin fuente.
_MAATE = "Ministerio de Ambiente y Energía et al. (2026)"
_NREL = "National Renewable Energy Laboratory (2026)"
_EC_MIX = "ARCONEL (2026b); CENACE (2026)"     # producción bruta de 2025 por tecnología (Tabla 4) y gas natural (Fig. 1.7)
_GAL_CELLS = {"GWP": _MAATE, "AP": "Ramirez et al. (2019)", "EP": "Ramirez et al. (2019)",
              "SMOG": "Ramirez et al. (2019)", "ODP": "Ramirez et al. (2019)", "ECOTOX": _NREL, "PM": "This study"}
GRID_SOURCE_CELLS = {
    "EC": {"GWP": _MAATE,
           **{c: f"Ramirez et al. (2019); Ramirez et al. (2020); {_EC_MIX}" for c in ("AP", "EP", "SMOG", "PM")},
           "ODP": f"{_NREL}; {_EC_MIX}", "ECOTOX": f"{_NREL}; {_EC_MIX}"},
    **{g: _GAL_CELLS for g in ("EC_GAL_SCZ", "EC_GAL_SCR", "EC_GAL_ISA")}}
# GWP oficial de las demás redes con autor institucional (la fuente del catálogo no lo cita como autor-año)
GRID_GWP_CELLS = {"CL": "Ministerio de Energía (2026)", "CO": "UPME (2026)", "MX": "SEMARNAT (2025)",
                  "PE": "MINAM (2024), as cited by Compañía de Minas Buenaventura (2025)"}
_GRID_REST = re.compile(r"\.\s+(?:AP, EP|AP:|Demás categorías)")


def grid_source_cells(R):
    """{categoría: celda «Source»} de la red de la corrida: la procedencia del caso si existe; si no, la fuente propia
    de cada categoría (GRID_SOURCE_CELLS) o, en las demás redes, la parte de la fuente del catálogo que corresponde al
    GWP y la que corresponde al resto de categorías."""
    gid = R["cfg"]["lca"]["grid"]
    g = catalog.get_grid(gid)
    src = catalog.source_en(g["source"])
    m = _GRID_REST.search(src)
    gwp_part, rest = (src[:m.start() + 1], src[m.start() + 1:]) if m else (src, src)
    out = {}
    for prop, cat in catalog.GRID_PROP_TO_CAT.items():
        if _prov(R).get(f"lca.grid_overrides.{prop}"):
            out[cat] = _source_cell(_src(R, f"lca.grid_overrides.{prop}", src))
        elif gid in GRID_SOURCE_CELLS:
            out[cat] = GRID_SOURCE_CELLS[gid][cat]
        else:
            out[cat] = (GRID_GWP_CELLS[gid] if cat == "GWP" and gid in GRID_GWP_CELLS
                        else _source_cell(gwp_part if cat == "GWP" else rest))
    return out


def grid_source_cell(R):
    """Celda «Source» de la fila de la red de la Tabla 1: las fuentes de todas sus categorías, sin repetir."""
    if _prov(R).get("lca.grid"):
        return _source_cell(_src(R, "lca.grid", R["grid"]["source"]))
    out = []
    for c in grid_source_cells(R).values():
        out += [x for x in c.split("; ") if x not in out and x != "This study"]
    return "; ".join(out) or "This study"


def external_heat_FU(X, p):
    """Calor externo (MJ por unidad funcional) de cada diseño X, con el mismo balance que usa diagnostics.py."""
    from . import diagnostics
    Rv = diagnostics._ev(np.asarray(X, float), p)
    return [float(q) / float(f) for q, f in zip(Rv["Q_ext_MJ_h"], Rv["fu_per_h"])]


def _ext_heat_txt(q):
    from . import diagnostics
    return "0" if q <= diagnostics.Q_TOL else n(q)


def _topsis_heat_note(R, qext):
    """Nota de la tabla de sensibilidad de TOPSIS: calor externo y umbral de autosuficiencia térmica en ε."""
    fu = _fu(R)
    thr = [v for v in ((R.get("diagnostics") or {}).get("thermal_threshold") or {}).get("variables", [])
           if v["variable"] == "heat_recovery"]
    t = (f"External heat: heat that the plant's own steam does not cover, supplied by the external source (MJ/{fu}); "
         "0 means a thermally self-sufficient design.")
    if thr:
        t += (f" At the base-case compromise, the design stays self-sufficient down to ε = {n(thr[0]['threshold'], 3)} "
              "(other variables fixed); below this threshold it is no longer self-sufficient and needs external heat.")
    if any(q > 0 and _ext_heat_txt(q) != "0" for q in qext):
        t += " Rows with external heat > 0 are not self-sufficient."
    return t


def make_tables(R):
    p, cfg = R["p"], R["cfg"]
    fs = R["feedstock"]
    props = fs["props"]
    fu = _fu(R)
    T = {}
    # ---------------- Table 1
    rows = []
    prop_labels = [("moisture_pct", "Moisture (as received)", "% w.b."), ("VM_pct", "Volatile matter", "% d.b."),
                   ("FC_pct", "Fixed carbon", "% d.b."), ("ash_pct", "Ash", "% d.b."),
                   ("C_pct", "C", "% d.b."), ("H_pct", "H", "% d.b."), ("O_pct", "O", "% d.b."),
                   ("N_pct", "N", "% d.b."), ("S_pct", "S", "% d.b."), ("bulk_density_kg_m3", "Bulk density", "kg/m³")]
    src_fs = fs["source"]
    ovr = (cfg.get("feedstock") or {}).get("overrides") or {}
    cat_fs = (catalog.FEEDSTOCKS.get(cfg["feedstock"]["id"]) or {}).get("props", {})
    psrc = (catalog.FEEDSTOCKS.get(cfg["feedstock"]["id"]) or {}).get("prop_sources") or {}

    def _overridden(k):       # cambiada por el usuario: distinta del valor del catálogo
        return k in ovr and ovr[k] is not None and not (cat_fs.get(k) is not None and _same(ovr[k], cat_fs[k]))
    for k, lab, u in prop_labels:
        v = props.get(k)
        rows.append([lab, n(v) if v is not None else "by difference", u,
                     _src(R, f"feedstock.overrides.{k}", USER if _overridden(k) else psrc.get(k, src_fs))])
    if not R["feedstock"]["HHV_given"]:
        hhv_src = "Estimated with the Channiwala and Parikh (2002) correlation"
    else:
        hhv_src = _src(R, "feedstock.overrides.HHV_MJ_kg",
                       USER if _overridden("HHV_MJ_kg") else psrc.get("HHV_MJ_kg", src_fs))
    rows.append(["HHV (dry basis)", n(R["feedstock"]["HHV_used_MJ_kg"]), "MJ/kg", hhv_src])
    pb = "process.bounds."
    b = cfg["process"]["bounds"]
    for key, lab, u in [("T_htc_C", "HTC temperature (bounds)", "°C"), ("t_htc_min", "HTC residence time (bounds)", "min"),
                        ("water_ratio", "Water-to-dry-biomass ratio (bounds)", "kg/kg"),
                        ("heat_recovery", "Heat-recovery effectiveness ε (bounds)", "-"),
                        ("water_recycle", "Process-water recycle fraction r (bounds)", "-"),
                        ("eta_tr", "Effluent-treatment efficiency η_tr (bounds)", "-")]:
        rows.append([lab, f"{n(b[key][0])} – {n(b[key][1])}", u,
                     _src(R, pb + key, _user_or(b[key], pb + key, DEFAULT_RANGE))])
    rows += [
        [_FEED_LABEL_EN[p.get("feed_basis", "wet")], n(p["feed_kg_h"]), "kg/h", _src(R, "process.feed_kg_h",
              _user_or(cfg["process"]["feed_kg_h"], "process.feed_kg_h", ASSUMED)
              if _same(p.get("feed_basis", "wet"), catalog.DEFAULTS["process"]["feed_basis"]) else USER)],
        ["Operating time", n(p["operating_h_y"]), "h/year", _src(R, "process.operating_h_y", _user_or(cfg["process"]["operating_h_y"], "process.operating_h_y", ASSUMED))],
        ["Feedstock transport distance", n(p["transport_km"]), "km", _src(R, "lca.transport_km", _user_or(cfg["lca"]["transport_km"], "lca.transport_km", ASSUMED))],
        ["Gasifier equivalence ratio (ER)", n(p["ER"]), "-",
         _src(R, "process.fixed.ER", catalog.PARAMS["ER"]["source"])],
        ["External heat source", {"electricity": "Electricity", "natural_gas": "Natural gas"}[
            p["external_heat_source"]], "-", _src(R, "process.fixed.external_heat_source",
                                           _user_or(p["external_heat_source"], "process.fixed.external_heat_source",
                                                    DEFAULT_SETTING))],
        ["Heat integration", {"internal": "Internal (own steam covers HTC and drying)",
                              "none": "None (all heat external; all steam exported)"}[p["heat_integration"]], "-",
         _src(R, "process.fixed.heat_integration",
              _user_or(p["heat_integration"], "process.fixed.heat_integration", DEFAULT_SETTING))],
        ["Export-steam credit", "Yes" if p["steam_credit"] else "No", "-",
         _src(R, "process.fixed.steam_credit",
              _user_or(bool(p["steam_credit"]), "process.fixed.steam_credit", DEFAULT_SETTING))],
        ["Functional unit", R["fu"], "-", _src(R, "process.functional_unit", "ISO 14040/14044")],
        ["Electricity grid", R["grid"]["name"], "-", _src(R, "lca.grid", R["grid"]["source"])],
    ]
    T["table1_feedstock_process"] = {"title": "Table ⟦T:feed⟧. Feedstock characterization and process parameters",
                                     "columns": ["Parameter", "Value", "Unit", "Source"],
                                     "rows": [r[:3] + [grid_source_cell(R) if r[0] == "Electricity grid"
                                                       else _source_cell(r[3])] for r in rows],
                                     "sources_full": [r[3] for r in rows],
                                     "note": "Full references are listed in the References section. The data basis and "
                                             "Monte Carlo range of the other parameters are given in Table "
                                             "⟦T:keypar⟧ and Table ⟦S:params⟧ (Supplementary Material)."}
    # ---------------- Table 2 (texto principal): parámetros influyentes y precios locales; se eligen antes que la S1,
    # que lista solo los parámetros que no están en las Tablas 1 y 2
    skip = {"feed_kg_h", "operating_h_y", "transport_km", "ER"}   # ya están en la Table 1
    sens, o2 = R["sens"], R["obj2"]
    top = set()
    for col in ("LCC", o2):
        top |= set(sens[col].abs().sort_values(ascending=False).index[:6])
    local = [k for k in catalog.LOCAL_PARAMS + catalog.PROJECT_PARAMS if k not in skip]
    keys = sorted(top, key=lambda k: -max(abs(sens.loc[k, "LCC"]), abs(sens.loc[k, o2]))) + \
        [k for k in local if k not in top]
    # ---------------- Table S1: el resto de los parámetros
    rows, full_s1 = [], []
    for k, pr in catalog.PARAMS.items():
        if k not in (skip - {"ER"}) | set(keys):     # ER se repite en la S1 porque varía en el Monte Carlo
            src, st = catalog.param_origin(k, p[k] if not isinstance(p[k], (bool, np.bool_)) else None,
                                           cfg.get("location"), cfg["feedstock"]["id"])
            rows.append([pr["label_en"], (("Yes" if p[k] else "No") if isinstance(p[k], (bool, np.bool_)) else n(p[k])),
                         catalog.unit_en(pr["unit"]),
                         _source_cell(_src(R, catalog.CONFIG_PATHS.get(k, f"params.{k}"), catalog.source_en(src))),
                         _smark(st)] + _mc_cols(R, k))
            full_s1.append(_src(R, catalog.CONFIG_PATHS.get(k, f"params.{k}"), catalog.source_en(src)))
    gid = cfg["lca"]["grid"]
    g = catalog.get_grid(gid)
    gv = catalog.GRID_VERIFIED_PROPS.get(gid, [])
    gc = catalog.GRID_CALCULATED_PROPS.get(gid, [])
    gcells = grid_source_cells(R)
    for prop, cat in catalog.GRID_PROP_TO_CAT.items():
        ci = catalog.CATEGORY_INFO[cat]
        rows.append([f"Grid ({g['name']}): {ci['label_en']}", n(p[f"grid_{cat}"]), f"{ci['unit']}/kWh",
                     gcells[cat],
                     _gmark(prop in gv or g.get("verified", False), prop in gc)] + _NO_MC)
        full_s1.append(_src(R, f"lca.grid_overrides.{prop}", catalog.source_en(g["source"])))
    for cat in catalog.CATEGORIES:
        info = catalog.TRACI[cat]
        if info["cf"]:
            vals = "; ".join(f"{s} {n(v, 3)}" for s, v in info["cf"].items())
            rows.append([f"TRACI 2.1/2.2 foreground CFs: {catalog.CATEGORY_INFO[cat]['label_en']}", vals, info["unit"],
                         _source_cell(info["source"]), _vmark(all(info["verified"].values()))] + _NO_MC)
            full_s1.append(info["source"])
    for key, bgd in catalog.BACKGROUND.items():
        vals = "; ".join(f"{c} {n(v, 3)}" for c, v in bgd["factors"].items())
        lit = bgd.get("literature_cats") or []
        calc = bgd.get("calculated_cats") or []
        rows.append([f"Background: {bgd.get('label_en', bgd['label'])}", vals, f"per {catalog.unit_en(bgd['unit'])}",
                     _source_cell(catalog.source_en(bgd["source"])),
                     _basis("calculated") if set(calc) >= set(catalog.CATEGORIES) else
                     f"{_basis('calculated')} ({', '.join(calc)}); {PENDING.lower()} (others)" if calc
                     else _vmark(bgd["verified"]) if not lit else
                     f"{_basis('literature')} ({', '.join(lit)}); {PENDING.lower()} (others)"] + _NO_MC)
        full_s1.append(catalog.source_en(bgd["source"]))
    o2s = R["obj2"]
    rows2, full2 = [], []
    for k in keys:
        pr = catalog.PARAMS[k]
        src, st = catalog.param_origin(k, p[k], cfg.get("location"), cfg["feedstock"]["id"])
        full2.append(_src(R, catalog.CONFIG_PATHS.get(k, f"params.{k}"), catalog.source_en(src)))
        rows2.append([pr["label_en"], nv(p[k]), catalog.unit_en(pr["unit"]), _source_cell(full2[-1]), _smark(st)]
                     + _mc_cols(R, k))
    cats2 = _basis_cats(r[4] for r in rows2)
    T["table2_inventory_cost"] = {"title": "Table ⟦S:params⟧. Other life-cycle inventory and cost parameters, with "
                                           "sources, data basis, Monte Carlo ranges and rank correlations",
                                  "columns": ["Parameter", "Value", "Unit", "Source", "Data basis",
                                              "Monte Carlo range", "ρ LCC", f"ρ {o2s}"], "rows": rows,
                                  "sources_full": full_s1,
                                  "note": "Parameters listed in Tables ⟦T:feed⟧ and ⟦T:keypar⟧ are not repeated. "
                                          "Columns and symbols as in Table ⟦T:keypar⟧."
                                          + _basis_note(tuple(_basis_cats((r[4] for r in rows), exclude=cats2)),
                                                        lead=" Other data basis categories: ", tail="")}
    T["table_s2_equations"] = {"title": "Table ⟦S:eq⟧. Model equations and their origin",
                               "columns": ["Block", "Equation", "Meaning", "Origin", "Source"],
                               "rows": [list(e) for e in EQUATIONS], "note": EQUATIONS_NOTE}
    # ---------------- Table 2 (texto principal)
    T["table2_key_parameters"] = {
        "title": f"Table ⟦T:keypar⟧. Most influential parameters at the TOPSIS compromise (six largest |ρ| for LCC and for "
                 f"{o2}) and local price parameters",
        "columns": ["Parameter", "Value", "Unit", "Source", "Data basis", "Monte Carlo range", "ρ LCC", f"ρ {o2}"],
        "rows": rows2, "sources_full": full2,
        "note": TABLE_S1_MC_NOTE.replace("ρ: Spearman rank correlation", "ρ: Spearman rank correlation (n = "
                                         f"{R['mc'].get('n_used', R['mc']['n'])}; approximate standard error ≤ "
                                         f"{n((R.get('diag') or {}).get('spearman_se_bound') or float('nan'), 2)})")
                + " " + _basis_note([r[4] for r in rows2])
                + " The other parameters are listed in Table ⟦S:params⟧ (Supplementary Material)."}
    # ---------------- Table 3: Pareto / compromiso
    F, X, out = R["front"]["F"], R["front"]["X"], R["front"]["out"]
    m = len(F)
    pick = {R["front"]["idx_min_f1"]: "Minimum LCC", R["front"]["idx_min_f2"]: f"Minimum {R['obj2']}"}
    seen = {(round(float(F[i, 0]), 6), round(float(F[i, 1]), 6)) for i in pick}
    for q in np.linspace(0, m - 1, 5).round().astype(int):
        key = (round(float(F[q, 0]), 6), round(float(F[q, 1]), 6))
        if key not in seen:       # un frente degenerado no repite filas idénticas
            seen.add(key)
            pick.setdefault(int(q), "Pareto point")
    pick[R["front"]["idx"]] = "TOPSIS compromise"
    o2 = _obj2(R)
    cols = ["Solution", "T (°C)", "t (min)", "Water ratio", "ε", "r", "η_tr", f"LCC (USD/{fu})",
            f"{R['obj2']} ({o2['unit']}/{fu})", "Y_daf", "EY"]
    rows = []
    for i in sorted(pick, key=lambda j: F[j, 0]):
        rows.append([pick[i], f"{X[i, 0]:.1f}", f"{X[i, 1]:.1f}", f"{X[i, 2]:.2f}", f"{X[i, 3]:.3f}", f"{X[i, 4]:.3f}",
                     f"{X[i, 5]:.3f}", n(F[i, 0]), n(F[i, 1]), f"{out['Y_daf'][i]:.3f}", f"{out['EY'][i]:.3f}"])
    T["table3_pareto"] = {"title": f"Table ⟦T:pareto⟧. Selected solutions of the Pareto front ({m} non-dominated solutions) "
                                   "and TOPSIS compromise", "columns": cols, "rows": rows,
                          "note": "Water ratio and r are the effective values used by the model: the slurry cannot be "
                                  "drier than the wet feedstock and recycle is capped by the water available "
                                  "(Methods 2.9). Y_daf and EY are single-pass values; organics re-absorbed through "
                                  "recycle are added to the hydrochar energy in Figure ⟦F:sankey⟧."}
    # ---------------- Table 4: Monte Carlo
    mc = R["mc"]["stats"]
    c = R["comp"]["out"]
    rows = []
    for key in ["LCC"] + catalog.CATEGORIES:
        st = mc[key]
        if key == "LCC":
            lab, unit = "LCC", f"USD/{fu}"
        else:
            ci = catalog.CATEGORY_INFO[key]
            lab, unit = f"{ci['label_en']} ({key})", f"{ci['unit']}/{fu}"
        rows.append([lab, unit, n(c[key]), n(st["mean"]), n(st["sd"]), n(st["p2_5"]), n(st["p97_5"])])
    T["table4_montecarlo"] = {
        "title": f"Table ⟦T:mc⟧. Monte Carlo results at the TOPSIS compromise "
                 f"(n = {R['mc'].get('n_used', R['mc']['n'])} feasible simulations of {R['mc']['n']})",
        "columns": ["Output", "Unit", "Deterministic", "Mean", "SD", "2.5th percentile", "97.5th percentile"],
        "rows": rows}
    # ---------------- Table 5: escenarios de escala del caso de estudio
    o2k = R["obj2"]
    cols = ["Scenario", "Feed, dry solids (kg/h)", "Feed, as received (kg/h)", "Operating hours (h/y)",
            "Throughput, as received (t/y)", f"LCC (USD/{fu})",
            f"GWP (kg CO2-eq/{fu})"] + ([f"{o2k} ({catalog.CATEGORY_INFO[o2k]['unit']}/{fu})"] if o2k != "GWP" else [])
    en = {"Mitad del caudal": "Half feed", "Caso base": "Base case", "Doble del caudal": "Double feed",
          "Estacional (4 000 h/año)": "Seasonal (4,000 h/y)"}
    if not cfg.get("case_id"):
        T["table5_scale"] = {
            "title": "Table ⟦S:scale⟧. Scale and operating-regime scenarios at the TOPSIS compromise (decision variables fixed)",
            "columns": cols,
            "rows": [[en.get(r["label"], r["label"]), n(r["feed_dry_kg_h"]), n(r["feed_wet_kg_h"]), n(r["operating_h_y"]),
                      n(r["t_y"]), n(r["LCC"]),
                      n(r["GWP"])] + ([n(r[o2k])] if o2k != "GWP" else []) for r in (R.get("scale") or [])],
            "note": "Base-case plant data are the case-study assumptions of Methods 2.1."
                    if any(r[4] for r in assumption_rows(R)) else None}
    # ---------------- Table 6: HTC + gasificación frente a gasificación directa
    rt = R.get("routes")
    if rt:
        iv = rt["paired_iv"]
        mo = rt["moisture"]
        rows = []
        for k in rt["keys"]:
            unit = f"USD/{fu}" if k == "LCC" else f"{catalog.CATEGORY_INFO[k]['unit']}/{fu}"
            lab = "LCC" if k == "LCC" else f"{catalog.CATEGORY_INFO[k]['label_en']} ({k})"
            cr = mo["crossover_pct"].get(k)
            mx = (mo.get("mc") or {}).get(k) or {}
            ctxt = "None in 10–90%"
            if cr is not None:
                ctxt = n(cr, 3) + (f" ({n(mx['p2_5'], 3)}–{n(mx['p97_5'], 3)})" if mx.get("p2_5") is not None else "")
                if mx.get("p2_5") is not None and mx.get("frac_with_crossover", 1) < 0.995:
                    ctxt += (f"; crossover in {_share(100 * mx['frac_with_crossover'])}% of simulations, none in "
                             "10–90% in the rest")
                ctxt += "; HTC lower " + ("above" if mo["htc_better_above"][k] else "below")
                if len(mo["crossings"][k]) > 1:
                    ctxt += f"; {len(mo['crossings'][k])} crossovers"
            pk = rt["p_htc_better"][k]
            rows.append([lab, unit, n(R["comp"]["out"][k]),
                         f"{n(iv['htc'][k]['p2_5'])}–{n(iv['htc'][k]['p97_5'])}", n(rt["out"][k]),
                         f"{n(iv['direct'][k]['p2_5'])}–{n(iv['direct'][k]['p97_5'])}",
                         _prob_en(round(pk * rt["n_paired"]), rt["n_paired"]) if pk == pk else "n.a.", ctxt])
        ha = rt.get("heat_alt")
        if ha:
            src_en = {"electricity": "electric", "natural_gas": "natural-gas"}[ha["source"]]
            for k in rt["keys"]:
                unit = f"USD/{fu}" if k == "LCC" else f"{catalog.CATEGORY_INFO[k]['unit']}/{fu}"
                lab = "LCC" if k == "LCC" else f"{catalog.CATEGORY_INFO[k]['label_en']} ({k})"
                cr = ha["moisture"]["crossover_pct"].get(k)
                ctxt = "None in 10–90%" if cr is None else (
                    n(cr, 3) + "; HTC lower " + ("above" if ha["moisture"]["htc_better_above"][k] else "below"))
                rows.append([f"{lab}, {src_en} external heat", unit, n(ha["htc"][k]), "–", n(ha["direct"][k]), "–",
                             "–", ctxt])
        pr = rt.get("press")
        if pr:
            for lab_r, row in (("23", pr["rows"]["base"]), ("0", pr["rows"]["no_loss"])):
                for k in pr["keys"]:
                    if k not in rt["keys"]:
                        continue
                    unit = f"USD/{fu}" if k == "LCC" else f"{catalog.CATEGORY_INFO[k]['unit']}/{fu}"
                    lab = "LCC" if k == "LCC" else f"{catalog.CATEGORY_INFO[k]['label_en']} ({k})"
                    fe = pr["f_eq"].get(k)
                    ctxt = ("–" if fe is None else f"HTC lower if press loss > {n(100 * fe, 2)}%")
                    rows.append([f"{lab}, direct with screw press ({n(100 * row['f'], 2)}% organic loss)", unit,
                                 n(R["comp"]["out"][k]), "–", n(row[k]), "–", "–", ctxt])
        ys = R.get("yield_scen")
        if ys:
            for k in rt["keys"]:
                if k not in ys["keys"]:
                    continue
                unit = f"USD/{fu}" if k == "LCC" else f"{catalog.CATEGORY_INFO[k]['unit']}/{fu}"
                lab = "LCC" if k == "LCC" else f"{catalog.CATEGORY_INFO[k]['label_en']} ({k})"
                rows.append([f"{lab}, high-yield scenario", unit, n(ys["high"][k]), "–", n(rt["out"][k]), "–", "–", "–"])
        T["table6_routes"] = {
            "title": "Table ⟦T:routes⟧. HTC + gasification (TOPSIS compromise) versus direct gasification of the same feedstock",
            "columns": ["Indicator", "Unit", "HTC + gasification", "95% interval", "Direct gasification",
                        "95% interval", "P(HTC lower) (%)", "Crossover moisture (% w.b.)"],
            "rows": rows,
            "note": f"Paired Monte Carlo with common random numbers: intervals and P use the {rt['n_paired']} simulations "
                    f"feasible in both routes (of {R['mc']['n']}); P is given with its Clopper–Pearson 95% confidence "
                    "interval in brackets, which reflects sampling error only. Crossover: feedstock moisture at which both routes give "
                    "the same value (same dry composition and dry-solids throughput; HTC at the compromise decision "
                    "variables, not re-optimized), with its Monte Carlo 95% interval in brackets."
                    + (f" Rows marked «{ {'electricity': 'electric', 'natural_gas': 'natural-gas'}[rt['heat_alt']['source']] } "
                       "external heat» repeat the comparison (deterministic) with the other external heat source; "
                       "only the route whose own steam does not cover drying and HTC uses external heat."
                       if rt.get("heat_alt") else "")
                    + (" Rows marked «screw press» evaluate the direct route with mechanical dewatering before the dryer "
                       "(Section 3.7; deterministic, analogue values from other residues), with the organic loss to the "
                       "press liquor at which it equals the HTC." if rt.get("press") else "")
                    + (" Rows marked «high-yield scenario» evaluate the HTC compromise design with the high-yield "
                       "parameters of Section 2.3 (deterministic, not re-optimized)." if R.get("yield_scen") else "")}
    # ---------------- Table 7: crédito por el vapor exportado (expansión del sistema)
    stm = R.get("steam")
    if stm:
        rname = {"htc": "HTC + gasification", "direct": "Direct gasification"}
        sk = stm["keys"]
        T["table7_steam"] = {
            "title": "Table ⟦S:steam⟧. Export-steam credit by system expansion at the TOPSIS compromise (decision variables fixed)",
            "columns": ["Route", "Steam credit", f"Exported steam (MJ/{fu})"]
                       + [f"{k} ({_unit_en(k)}/{fu})" for k in sk],
            "rows": [[rname[r["route"]], "Yes" if r["credit"] else "No", n(r["Q_exp_MJ_FU"])] + [n(r[k]) for k in sk]
                     for r in stm["rows"]],
            "note": "With credit, the exported steam displaces natural gas burnt in a boiler (boiler efficiency η_ng, "
                    "natural-gas price and natural-gas impact factors of the base case). Base case: "
                    + ("with credit." if stm["base_credit"] else "without credit.")}
    # ---------------- estructura del LCC y del CAPEX por equipo de cada ruta comparada (texto principal)
    routes_lcc = [("HTC + gasification", R["comp"]["cost_FU"], R["comp"]["capex_USD"], R["comp"]["out"]["LCC"])]
    if R.get("routes"):
        rt_ = R["routes"]
        routes_lcc.append(("Direct gasification", rt_["cost_FU"], rt_["capex_USD"], rt_["out"]["LCC"]))
    rows = []
    for k in catalog.COST_ITEMS:
        vals = [r[1].get(k, 0.0) for r in routes_lcc]
        if all(abs(v) < 1e-12 for v in vals):
            continue
        rows.append([f"{catalog.COST_LABELS[k]} (USD/{fu})"] + [n(v) for v in vals]
                    + [f"{n(100 * v / r[3], 3)}" if r[3] else "–" for v, r in zip(vals, routes_lcc)])
    rows.append([f"LCC (USD/{fu})"] + [n(r[3]) for r in routes_lcc] + ["100" for _ in routes_lcc])
    capex_lab = {"reactor": "HTC reactor", "heat_exchanger": "Heat exchanger", "gasifier_boiler": "Gasifier + boiler",
                 "filter_dryer": "Filter + dryer", "effluent_plant": "Effluent plant"}
    for k, lab in capex_lab.items():
        vals = [r[2].get(k, 0.0) for r in routes_lcc]
        if all(v <= 0 for v in vals):
            continue
        tot = [sum(r[2].values()) for r in routes_lcc]
        rows.append([f"CAPEX: {lab} (M USD, installed)"] + [n(v / 1e6, 3) for v in vals]
                    + [f"{n(100 * v / t, 3)}" if t else "–" for v, t in zip(vals, tot)])
    rows.append(["CAPEX: total (M USD, installed)"] + [n(sum(r[2].values()) / 1e6, 3) for r in routes_lcc]
                + ["100" for _ in routes_lcc])
    T["table_lcc_structure"] = {
        "title": f"Table ⟦T:lcc⟧. Structure of the life-cycle cost per {fu} and installed CAPEX by equipment of the "
                 + ("routes compared" if len(routes_lcc) > 1 else "TOPSIS compromise"),
        "columns": ["Item"] + [r[0] for r in routes_lcc] + [f"Share, {r[0]} (%)" for r in routes_lcc],
        "rows": rows,
        "note": f"Annualized CAPEX with the capital recovery factor (i = {n(100 * p['discount_rate'])} %, "
                f"n = {n(p['lifetime_y'])} years); maintenance as a fraction of CAPEX; installed CAPEX includes the "
                f"installation factor ({n(p['install_factor'])}). HTC + gasification at the TOPSIS compromise."}
    # ---------------- sensibilidad del compromiso a TOPSIS (material suplementario)
    ts = R.get("topsis_sens")
    if ts and len(R["front"]["F"]) > 1:
        qext = external_heat_FU([r["x"] for r in ts["rows"]], p)
        labn = {"vector": "Vector", "minmax": "Min-max"}
        T["table_topsis_sensitivity"] = {
            "title": "Table ⟦S:topsis⟧. TOPSIS compromise with vector and min-max normalization and three weight sets "
                     "(points of the same Pareto front, not re-optimized)",
            "columns": ["Normalization", "Weights (LCC/" + R["obj2"] + ")", f"LCC (USD/{fu})",
                        f"{R['obj2']} ({_obj2(R)['unit']}/{fu})", "T (°C)", "t (min)", "Water ratio", "ε", "r", "η_tr",
                        f"External heat (MJ/{fu})"],
            "rows": [[labn[r["normalization"]] + (" (base case)" if r["base"] else ""),
                      f"{nv(r['weights'][0])}/{nv(r['weights'][1])}", n(r["f1"]), n(r["f2"])]
                     + [f"{v:.3g}" for v in r["x"]] + [_ext_heat_txt(q)] for r, q in zip(ts["rows"], qext)],
            "note": _topsis_heat_note(R, qext)}
    # ---------------- Table 5: comparación con el estudio publicado (solo con caso de validación)
    val = R.get("validation")
    if val:
        case = _case(R)
        en = {r["key"]: r.get("label_en", r["label"]) for r in case["reported"]}
        kinds = {r["key"]: r.get("kind", "ratio") for r in case["reported"]}
        rows = []
        for r in val["rows"]:
            verdict = "n/a (modified)" if r["within"] is None else ("Yes" if r["within"] else "No")
            kind = {"ratio": f"ratio within ×{r['tolerance']:g}" if r.get("tolerance") else "ratio",
                    "min_share": "share ≥ published threshold", "top_stage": "stage ranked first"}[kinds[r["key"]]]
            circ = n(r["circula"], 3)
            rows.append([en[r["key"]], circ, n(r["published"], 3), r["unit"],
                         n(r["ratio"], 3) if r["ratio"] is not None else "n.d.", kind, verdict,
                         "Yes" if r["like_for_like"] else "No", r["page"]])
        mod = " Configuration differs from the published case: the comparison is informative only." \
            if val["modified"] else ""
        T["table5_validation"] = {
            "title": f"Table ⟦S:validation⟧. Comparison with published results ({val['short']}); magnitudes per hour of operation or "
                     f"per the basis stated for each metric; hierarchy metrics compare shares or stage order.{mod}",
            "columns": ["Metric", "This study", "Published", "Unit", "Ratio (model/published)", "Comparison",
                        "Verdict", "Like-for-like", "Page"], "rows": rows}
    for t in T.values():       # las marcas internas de trabajo del catálogo no van al manuscrito
        t["rows"] = [[_num(R, _clean_src(c)) if isinstance(c, str) else c for c in row] for row in t["rows"]]
        t["title"] = _num(R, t["title"])
        if t.get("note"):
            t["note"] = _num(R, t["note"])
    return T


# ---------------------------------------------------------------------------------------------------------
# Narrativa (español). Devuelve listas de párrafos por sección
# ---------------------------------------------------------------------------------------------------------
def _fmt_val(v):
    if isinstance(v, (list, tuple)):
        return " a ".join(n(x) for x in v)
    if isinstance(v, bool):
        return "sí" if v else "no"
    if isinstance(v, (int, float)):
        return n(v)
    return str(v)


def _provenance_section(R, num="2.12"):
    """Sección de Métodos: de dónde sale cada parámetro del caso de validación."""
    from . import pipeline
    case, cfg = _case(R), R["cfg"]
    units = {f["key"]: f["unit"] for f in catalog.FIELDS}
    art, ass = [], []
    for pv in case["provenance"]:
        v = pipeline.effective_value(cfg, pv["key"])
        u = units.get(pv["key"], "")
        txt = f"{pv['label']} = {_fmt_val(v)}{' ' + u if u else ''}"
        if pv["origin"] == "article":
            art.append(f"{txt}, {pv['source']}")
        else:
            ass.append(f"{txt}: {pv['note'].rstrip('. ')}.")
    intro = (f"La configuración parte del caso publicado por {case['short']}. ")
    if R["validation"]["modified"]:
        intro += ("La configuración difiere de ese caso: los valores de abajo son los de este análisis y la "
                  "procedencia describe el caso original. ")
    return (f"{num} Procedencia de los parámetros del caso de referencia", [
        intro + "Parámetros reportados por el artículo: " + "; ".join(art) + ".",
        "Supuestos del modelo, que el artículo no reporta: " + " ".join(ass)])


def _hhv_origin_es(R):
    ovr = (R["cfg"].get("feedstock") or {}).get("overrides") or {}
    if not R["feedstock"]["HHV_given"]:
        return "estimado con esa correlación"
    return "dato del proyecto" if "HHV_MJ_kg" in ovr else "medido"


def _validation_pointer(R):
    """Frase de 2.11 que remite a la Tabla S3 cuando la corrida parte de un caso de validación."""
    val = R.get("validation")
    if not val:
        return ""
    txt = (f" Los resultados del modelo con los datos de {val['short']} se comparan con los publicados en ese "
           f"estudio en la Tabla ⟦S:validation⟧ del material suplementario.")
    if R["cfg"].get("case_id") == "leiva2025":
        txt += (" Ese estudio obtiene sus balances con Aspen HYSYS, p. 4, no publica las ecuaciones y no incluye "
                "CAPEX ni incertidumbre; el modelo emplea correlaciones abiertas y no lineales con cada coeficiente "
                "trazable.")
    return txt


def _y_inf_is_cocoa(R):
    own = R["feedstock"]["props"].get("y_inf")
    cat = (catalog.FEEDSTOCKS.get(R["cfg"]["feedstock"]["id"]) or {}).get("props", {}).get("y_inf")
    return (own not in (None, "") and cat is not None and abs(float(own) - float(cat)) < 1e-12
            and R["cfg"]["feedstock"]["id"] == "cocoa_pod_husk" and R["mc"]["pm"].get("y_inf") is not None)


def _y_inf_note_es(R):
    """Frase de Métodos 2.3 cuando el residuo trae su propio y∞ (catálogo o dato del usuario)."""
    own = R["feedstock"]["props"].get("y_inf")
    if own in (None, ""):
        return ""
    gen = n(catalog.PARAMS["y_inf"]["value"])
    if _y_inf_is_cocoa(R):
        pm = R["mc"]["pm"].get("y_inf")
        return (f" El y∞ de la cáscara de mazorca de cacao se ajustó a sus rendimientos medidos a 200-225 °C "
                f"(Landázuri et al., 2023; Susanti et al., 2022), con y₀, k_y y la retención de cenizas generales, porque "
                f"el y∞ general ({gen}) subestima esos rendimientos en 15-20 puntos; en el Monte Carlo varía "
                f"±{n(100 * pm, 3)} %. Las condiciones de esos ensayos y el dato a baja severidad se describen en la "
                f"Nota ⟦N:yinf⟧.")
    return f" El y∞ de este residuo es un dato del proyecto; el general es {gen}."


def _note_yinf(R):
    """Nota suplementaria: ajuste de y∞ de la cáscara de mazorca de cacao."""
    if not _y_inf_is_cocoa(R):
        return []
    return [f"Los ensayos usados en el ajuste de y∞ no son HTC en agua pura ni de 30-60 min: Landázuri et al. (2023) "
            f"añadieron ácido cítrico (0.18 g en 90 mL) y trabajaron 2-6 h, y Susanti et al. (2022) lavaron la cáscara, "
            f"mantuvieron 24 h y lavaron el hidrochar con etanol. Por otra parte, " + _yield_point_txt(R),
            "y∞ depende de las cenizas que retiene el hidrochar (0.47 si quedan todas y 0.67 si no queda ninguna); las "
            "cenizas de Susanti et al. (11.7 %) proceden de otra publicación. Landázuri et al. secaron la cáscara y el "
            "hidrochar a 40 °C y la cáscara conserva 6.1 % de humedad; si el rendimiento publicado está en esa base, y∞ "
            "sería ≈ 0.59."]


def _note_spec(R):
    """Nota suplementaria: en qué se basa la especiación de los orgánicos del efluente (los valores, los factores
    USEtox y los rangos del Monte Carlo están en Métodos 2.6 y en las Tablas 2 y S1)."""
    return ["La especiación de los orgánicos residuales del efluente es un supuesto, no un ajuste. La orientan las "
            "medidas de Urbanowska et al. (2020), con ácidos orgánicos dominantes, fenoles ~5 % de lo cuantificado y "
            "sin furanos detectados, y de Corvalán et al. (2021), con ácido acético 29.07 y fenol 1.95 kg/t; la "
            "fracción de furanos es una cota, porque no se detectaron."]


def _note_feed(R):
    """Nota suplementaria: procedencia de las propiedades del residuo."""
    t = str(R["feedstock"]["source"]).split("docs/")[0]
    if _y_inf_is_cocoa(R):        # el ajuste de y∞ se describe en su propia nota
        t = t.split("Rendimiento asintótico del hidrochar")[0]
    t = _clean_src(_DOC_PATH.sub("", t))
    t = re.sub(r"[\s.;,]+$", "", _CUT_SRC.split(t)[0].strip())
    # sin revista, volumen ni DOI: están en la lista de referencias
    t = re.sub(r"(\(\d{4}[a-z]?\)), [^;()]*?\d+(?:\(\d+\))?:[^,;]*, doi:[^,;\s]+", r"\1", t)
    return [f"Procedencia de las propiedades de la Tabla ⟦T:feed⟧ ({R['feedstock']['name']}): {t.rstrip('. ')}."]


# Grupos de parámetros inciertos para describir en 2.10 la amplitud realmente muestreada (R["mc"]["pm"]).
# (etiqueta, claves, explícito): con «explícito» se nombra cada parámetro con su amplitud; si no, se da la amplitud más
# común del grupo y se nombran las excepciones.
_MC_GROUPS = [
    ("precios y costos unitarios", ("electricity_USD_kWh", "biomass_USD_t", "transport_USD_tkm", "transport_fixed_USD_t",
                                    "water_USD_m3", "natural_gas_USD_MJ", "labor_USD_worker_y", "ash_disposal_USD_t",
                                    "reagent_USD_kgCOD", "install_factor", "maintenance_frac"), False),
    ("costos de referencia de los equipos", ("capex_reactor_USD", "capex_hx_USD", "capex_gasifier_USD",
                                             "capex_dryer_USD", "capex_effluent_USD"), False),
    ("coeficientes de rendimiento y de proceso",
     ("y0", "y_inf", "k_y", "g0", "g1", "a_ret", "d1", "d2", "n_ret", "s_ret", "cp_b", "U_HX", "f_loss", "cake_m_hi",
      "cake_m_lo", "cake_k_f", "eta_dry", "eta_pump", "e_aux_kWh_t", "blower_kWh_kg", "ER", "CGE_0", "eta_b", "f_NOx",
      "k_acc", "e_tr_kWh_kgCOD"), False),
    ("factores de emisión de primer plano", ("ef_CH4_kg_TJ", "ef_N2O_kg_TJ", "ef_PM_kg_GJ", "ef_CO_kg_GJ"), True),
    ("fracciones de especiación", ("f_furans", "f_phenolics"), True),
    ("multiplicadores de la red y del segundo plano", ("grid_mult", "background_mult"), False),
    ("parámetros financieros (tasa de descuento y vida útil)", ("discount_rate", "lifetime_y"), False),
]
_MC_NAMES = {"ef_CH4_kg_TJ": "CH₄", "ef_N2O_kg_TJ": "N₂O", "ef_PM_kg_GJ": "PM2.5", "ef_CO_kg_GJ": "CO",
             "y_inf": "y∞", "CGE_0": "CGE₀", "e_tr_kWh_kgCOD": "e_tr", "f_NOx": "f_NOx"}


def _amp(v):
    """Amplitud ± como porcentaje sin ceros sobrantes (0.175 -> «17.5»)."""
    return f"{100 * float(v):.4g}"


def _list_es(items):
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " y " + items[-1]


def mc_amplitude_text(R):
    """Descripción (2.10) de las amplitudes ± efectivamente muestreadas por el Monte Carlo, con las del residuo y las
    fijadas por el usuario ya aplicadas (R["mc"]["pm"]), agrupadas por categoría."""
    pm = R["mc"]["pm"]
    done, parts = set(), []
    groups = [(lab, [k for k in keys if k in pm], ex) for lab, keys, ex in _MC_GROUPS]
    rest = [k for k in pm if not any(k in keys for _, keys, _ in _MC_GROUPS)]
    if rest:
        groups.append(("otros parámetros", rest, False))
    for lab, ks, explicit in groups:
        if not ks:
            continue
        done.update(ks)
        by = {}
        for k in ks:
            by.setdefault(round(float(pm[k]), 6), []).append(_MC_NAMES.get(k, k))
        if len(by) == 1:
            parts.append(f"{lab} ±{_amp(next(iter(by)))} %")
        elif explicit:
            sub = [f"{_list_es(by[v])} ±{_amp(v)} %" for v in sorted(by, key=lambda v: -len(by[v]) * 1e3 - v)]
            parts.append(f"{lab} ({_list_es(sub)})")
        else:
            mode = max(by, key=lambda v: (len(by[v]), -v))
            exc = [f"{_list_es(by[v])} ±{_amp(v)} %" for v in sorted(by) if v != mode]
            lo, hi = min(by), max(by)
            parts.append(f"{lab} ±{_amp(mode)} %, con amplitud propia en {_list_es(exc)}"
                         if hi != lo else f"{lab} ±{_amp(mode)} %")
    own = ""
    if "y_inf" in pm and abs(float(pm["y_inf"]) - float(catalog.PARAMS["y_inf"]["pm"])) > 1e-12:
        own = (f" La amplitud de y∞ la fija el residuo (sección 2.3), no el valor general de "
               f"±{_amp(catalog.PARAMS['y_inf']['pm'])} %.")
    return "; ".join(parts) + "." + own


def _yield_point_txt(R):
    """Frase de 2.3 sobre el dato del residuo a la severidad del compromiso que el caso base no reproduce."""
    ys = R.get("yield_scen")
    if not ys:
        return (f"ninguno mide a la severidad del compromiso, de modo que el rendimiento a {R['comp']['x'][0]:.0f} °C y "
                f"{R['comp']['x'][1]:.0f} min lo fijan y₀ y k_y generales, no el ajuste. ")
    pt = ys["point"]
    return (f"el único dato a una severidad comparable a la del compromiso (log R₀ = {ys['logR0_comp']:.2f}) es el de "
            f"Landázuri et al. (2023) a {pt['T_C']:.0f} °C y 2-6 h (log R₀ = {pt['logR0'][0]:.2f}-{pt['logR0'][1]:.2f}): "
            f"{n(100 * pt['Y_meas'], 4)} % de rendimiento seco, frente a {n(100 * pt['Y_base'], 3)} % del modelo en la misma base "
            f"(seca, con las cenizas retenidas) y promediado en {min(pt['t_min']) / 60:g}-{max(pt['t_min']) / 60:g} h; el {n(R['comp']['out']['Y_daf'], 3)} kg/kg del "
            f"compromiso (Tabla ⟦T:pareto⟧) está en base seca libre de cenizas y a {R['comp']['x'][1]:.0f} min. Ni con "
            f"y₀ ≈ 1 ({nv(ys['y0'])}, con y∞ reajustado) la curva lo alcanza ({n(100 * pt['Y_high'], 3)} %), porque empieza a caer en log R₀ = 3, así que el "
            f"modelo subestima el rendimiento de este residuo a baja severidad. El dato puede estar sobrestimado (el "
            f"hidrochar se secó a 40 °C y el ácido cítrico equivale al 3 % de la masa de cáscara), por lo que no entra en "
            f"el caso base y se evalúa como escenario de rendimiento alto, con y₀ ≈ 1 e y∞ reajustado (sección 3.7). ")


def _yield_scen_txt(R):
    """Resultado del escenario de rendimiento alto (diseño de compromiso sin reoptimizar)."""
    ys = R.get("yield_scen")
    if not ys:
        return ""
    b, h, fu, rt = ys["base"], ys["high"], _fu_es(R), R.get("routes")
    t = (f"Escenario de rendimiento alto ({'Nota ⟦N:yinf⟧' if _y_inf_is_cocoa(R) else 'sección 2.3'}; y₀ = {nv(ys['y0'])}, y∞ = {nv(ys['y_inf'])}), en el diseño de "
         f"compromiso, con las variables de decisión fijas y sin reoptimizar: Y_daf pasa de {n(b['Y_daf'])} a {n(h['Y_daf'])} y EY de {n(b['EY'])} a "
         f"{n(h['EY'])}; " + "; ".join(f"el {k} pasa de {n(b[k])} a {n(h[k])}" for k in ys["keys"]
                                       if k not in ("Y_daf", "EY")) + f" por {fu}")
    if rt:
        o = rt["out"]
        ks = [k for k in rt["keys"] if k in b]
        flip = [k for k in ks if (b[k] < o[k]) != (h[k] < o[k])]
        t += (f" (ruta directa: " + "; ".join(f"{k} {n(o[k])}" for k in ks) + "). "
              + ("La comparación con la ruta directa cambia de signo en " + ", ".join(flip) + "." if flip else
                 "La comparación con la ruta directa no cambia de signo, pero la diferencia se reduce: "
                 + "; ".join(f"{k} {n(100 * (b[k] / o[k] - 1), 2)} % → {n(100 * (h[k] / o[k] - 1), 2)} %"
                             for k in ks) + ".")
              )
    else:
        t += "."
    return t


def _press_txt(R, short=False):
    """Escenario con prensa de tornillo antes del secador de la ruta directa (sección 3.8 y resumen)."""
    pr = (R.get("routes") or {}).get("press")
    if not pr:
        return ""
    c, fu, b, z = R["comp"]["out"], _fu_es(R), pr["rows"]["base"], pr["rows"]["no_loss"]
    rt = R["routes"]
    ks = [k for k in pr["keys"] if k in rt["keys"]]

    def lst(xs):
        return ", ".join(xs[:-1]) + " y " + xs[-1] if len(xs) > 1 else xs[0]

    def who(row):
        h = [k for k in ks if c[k] < row[k]]
        d = [k for k in ks if c[k] >= row[k]]
        if not d:
            return "el HTC da menos en los tres indicadores" if len(h) == 3 else "el HTC da menos en " + lst(h)
        if not h:
            return "la ruta directa da menos en los tres indicadores" if len(d) == 3 else "la ruta directa da menos en " + lst(d)
        return "el HTC da menos en " + lst(h) + " y la ruta directa en " + lst(d)

    eq = [f"el {k} si la pérdida supera el {n(100 * f, 2)} %" for k, f in pr["f_eq"].items() if f is not None and k in ks]
    if short:
        return (f" Con una prensa de tornillo antes del secador de la ruta directa (valores análogos de otros residuos), "
                f"{who(b)} con la pérdida supuesta de {n(100 * b['f'], 2)} % de la materia orgánica al líquido prensado, "
                f"y {who(z)} sin pérdida: la comparación depende de esa pérdida, sin datos para este residuo (los análogos dan "
                f"{100 * catalog.PRESS_LOSS_ANALOGS[0]:.0f}-{100 * catalog.PRESS_LOSS_ANALOGS[2]:.0f} %).")
    t = ("La comparación anterior supone que la ruta directa seca térmicamente toda la humedad, sin desaguado mecánico "
         "previo. Escenario con prensa de tornillo antes del secador, con valores análogos de otros residuos (Tabla ⟦S:params⟧): "
         f"la torta sale con {n(100 * pr['moisture'], 2)} % de humedad, la prensa consume {pr['e_kWh_tDM']:g} kWh/t seca "
         "y el líquido prensado se trata como efluente con el η_tr del compromiso; como es jugo crudo, sin degradación "
         "hidrotermal, su ecotoxicidad se caracteriza sin furanos. "
         f"Con la pérdida supuesta ({n(100 * b['f'], 2)} % de la materia orgánica seca al líquido), la ruta directa "
         f"evapora {n(b['m_evap_kg_h'])} kg/h, cubre el secado con su propio vapor ({n(b['Q_ext_MJ_h'])} MJ/h de calor "
         f"externo) y da " + "; ".join(f"{k} {n(b[k])}" for k in ks)
         + f" por {fu}; sin pérdida, " + "; ".join(f"{k} {n(z[k])}" for k in ks)
         + f" (HTC: " + "; ".join(f"{k} {n(c[k])}" for k in ks) + f"). Con la pérdida supuesta {who(b)}; sin "
         f"pérdida, {who(z)}. Así, secar sin prensa desfavorece a la ruta directa en el calor de secado, pero la prensa "
         "solo la favorece si la pérdida al líquido es pequeña: ")
    t += ("el HTC es preferible en " + lst(eq) + ". " if eq else "la preferencia no cambia entre 0 y 50 % de pérdida. ")
    lo, hi, rz = catalog.PRESS_LOSS_ANALOGS
    t += (f"Los análogos acotan esa pérdida: {100 * lo:.0f}-{100 * hi:.0f} % de la materia seca de ensilajes en "
          f"prensas de tornillo (Scholz et al., 2009) y {n(100 * rz, 3)} % de los sólidos de pulpa de café en una prensa "
          "hidráulica sin pretratamiento (Rolz et al., 1980); el valor supuesto es el más desfavorable para la prensa. ")
    win = [k for k, f in pr["f_eq"].items() if k in ks and (f is None or f > hi) and c[k] >= z[k]]
    if win:
        t += (f"Con las pérdidas medidas en prensas de tornillo (≤ {100 * hi:.0f} %), la ruta directa con prensa da "
              f"menos {lst(win)} que el HTC. ")
    cm = z.get("capex_max_USD")
    if cm:
        (q1, q2), (c1, c2) = catalog.PRESS_COST_REF["kg_h"], catalog.PRESS_COST_REF["USD"]
        ex = math.log(c2 / c1) / math.log(q2 / q1)
        F = float(model.feed_rates(R["p"])[1])
        est = c1 * (F / q1) ** ex * float(R["p"]["install_factor"])
        t += (f"El costo de la prensa no entra en el LCC: sin pérdida, la ruta directa con prensa sigue costando menos "
              f"que el HTC mientras la prensa instalada cueste menos de {n(cm / 1e6, 3)} M USD. Como orden de magnitud, "
              f"las dos prensas de tornillo de Ozturk et al. (2025; {n(q1 / 1e3, 3)} y {n(q2 / 1e3, 3)} t/h, "
              f"{n(c1 / 1e6, 3)} y {n(c2 / 1e6, 3)} M USD de compra, biblioteca de SuperPro) escaladas a "
              f"{n(F / 1e3, 3)} t/h tal como se recibe (exponente {n(ex, 2)}, fuera de su rango) e instaladas con el "
              f"factor {n(float(R['p']['install_factor']), 2)} dan ≈ {n(est / 1e6, 2)} M USD; los umbrales de pérdida del LCC "
              "son, por tanto, cotas superiores. ")
    return t + "Los umbrales son deterministas y dependen además del η_tr aplicado al líquido prensado."


def _cite_es(c):
    """Cita de una celda «Source» (inglés) en el texto en español: «Autor (año)» → «Autor, año»."""
    return re.sub(r" \(((?:19|20)\d\d[a-z]?)\)$", r", \1", c.replace(" and ", " y "))


def _grid_methods_es(R):
    """Frase de 2.7 sobre la electricidad de la red: factor de GWP con su fuente y origen de las demás categorías."""
    cells = grid_source_cells(R)
    gwp = n(R["p"]["grid_GWP"], 4)
    cg = "; ".join(_cite_es(c) for c in cells["GWP"].split("; "))
    t = f"la electricidad de la red ({gwp} kg CO₂-eq/kWh; {cg})"
    gid = R["cfg"]["lca"]["grid"]
    if _prov(R):
        return t
    if gid == "EC":
        t += (" tiene además acidificación, eutrofización, smog y material particulado calculados con los factores de "
              "emisión de las centrales ecuatorianas por tecnología (Ramirez et al., 2019, 2020), y agotamiento del "
              "ozono y ecotoxicidad calculados con los factores de ciclo de vida por tecnología de la U.S. Life Cycle "
              "Inventory Database (National Renewable Energy Laboratory, 2026); en ambos casos los factores se "
              "ponderan con la producción bruta de 2025 del S.N.I. por tecnología (ARCONEL, 2026b; CENACE, 2026)")
    elif gid in ("EC_GAL_SCZ", "EC_GAL_SCR", "EC_GAL_ISA"):
        t += (" tiene además acidificación, eutrofización, smog y agotamiento del ozono escalados al GWP con los "
              "factores de los motores de combustión interna ecuatorianos (Ramirez et al., 2019), y ecotoxicidad "
              "escalada con la razón ecotoxicidad/GWP de la generación con petróleo de la U.S. Life Cycle Inventory "
              "Database (National Renewable Energy Laboratory, 2026)")
    return t


def _methods(R):
    p, cfg = R["p"], R["cfg"]
    fs = R["feedstock"]
    fu, fu_es = R["fu"], catalog.FUNCTIONAL_UNITS[R["fu"]]
    opt, unc = cfg["optimization"], cfg["uncertainty"]
    nd = _nsga_defaults()
    b = cfg["process"]["bounds"]
    o2 = _obj2(R)
    n_unc = len(R["mc"]["unc_names"])
    g = R["grid"]
    heat = {"electricity": "electricidad (η = %s)" % n(p["eta_el"]),
            "natural_gas": "gas natural (η = %s)" % n(p["eta_ng"])}[p["external_heat_source"]]
    sec = []
    cs = not R["cfg"].get("case_id") and any(r[4] for r in assumption_rows(R))  # los supuestos dan caudal, horas y distancia
    sec.append(("2.1 Unidad funcional y límites del sistema", [
        f"Los modelos de proceso, de inventario y de costo descritos en esta sección, la optimización multiobjetivo y "
        f"el análisis de incertidumbre se implementaron en CIRCULA v{R['version']}, una herramienta de código abierto "
        f"(véase Disponibilidad de datos y código). Los parámetros que no figuran en las tablas del texto, con la base "
        f"de sus datos y su rango en el Monte Carlo, están en la Tabla ⟦S:params⟧ y las ecuaciones y su origen en la Tabla ⟦S:eq⟧ del material "
        f"suplementario. "
        f"La unidad funcional es {fu_es} ({_fu_es(R)}) y todos los resultados, que incluyen el costo del ciclo de vida, los impactos y los objetivos, se "
        f"expresan por esa unidad (ISO 14040:2006; ISO 14044:2006). El sistema se analiza de la cuna a la puerta de "
        f"la planta e incluye: el transporte del residuo"
        + ("" if cs else f", que cubre {n(p['transport_km'])} km en línea recta,")
        + f" convertido en distancia por carretera con una tortuosidad "
        f"τ = {n(p['tortuosity'])}{' e ida y vuelta para el costo' if p['transport_roundtrip'] else ', solo de ida'}; la carbonización "
        f"hidrotermal (HTC) con integración térmica; la separación sólido-líquido y el secado del hidrochar; su "
        f"gasificación con quemador y caldera de vapor; el tratamiento de la purga acuosa; y la disposición de las "
        f"cenizas, con transporte de {n(p['ash_km'])} km."
        + ("" if cs else f" Durante {_nv(p['operating_h_y'])} h/año, la planta procesa " + _feed_text(p) + ".")
        + f" El CO₂ biogénico se informa, pero no se suma al "
        f"calentamiento global. El inventario del ACV no incluye la construcción de la planta ni los reactivos del "
        f"tratamiento de efluentes. La Tabla ⟦S:eq⟧ indica para cada ecuación si procede de la literatura, si "
        f"es una adaptación o si es una forma funcional propia de este estudio y, en ese caso, en qué literatura se basa."]
        + ([] if R["cfg"].get("case_id") else [_case_study_text(R)])))
    sec.append(("2.2 Caracterización del residuo", [
        f"El residuo es «{fs['name']}»; sus propiedades (Tabla ⟦T:feed⟧) proceden de "
        f"{_and_list([c.replace(' and ', ' y ') for c in (_cites(_clean_src(fs['source']), 6) or ['la fuente indicada en la tabla'])])}, "
        f"y su procedencia detallada se da en la Nota ⟦N:feed⟧. La humedad se expresa en base húmeda y las demás "
        f"propiedades en base seca. Cuando no hay calorimetría, el poder calorífico superior se estima con la "
        f"correlación de Channiwala y Parikh (2002): HHV = 0.3491 C + 1.1783 H + 0.1005 S − 0.1034 O − 0.0151 N − "
        f"0.0211 A, con porcentajes en base seca. Aquí el HHV usado es {n(fs['HHV_used_MJ_kg'])} MJ/kg, "
        f"{_hhv_origin_es(R)}. Los datos de entrada cumplen "
        f"VM + FC + A = 100 ± 1, C + H + O + N + S + A = 100 ± 2, con O por diferencia si falta, y 0 ≤ humedad < 95 %."]))
    sec.append(("2.3 Modelo de la carbonización hidrotermal (HTC)", [
        f"La severidad se calcula con el factor de severidad de Overend y Chornet (1987), aplicado a la HTC como en Jeder et al. (2018): log R₀ = log₁₀[t · exp((T − 100)/14.75)], "
        f"con t en min y T en °C. El rendimiento de hidrochar orgánico, en base seca sin cenizas, decrece con la "
        f"severidad: Y_daf = y∞ + (y₀ − y∞) · exp[−k_y (log R₀ − 3)]"
        + (f" + b_r · r, con y₀ = {n(p['y0'])}, y∞ = {n(p['y_inf'])}, k_y = {n(p['k_y'])} y b_r = {n(p['b_r'])}."
           if p["b_r"] else f", con y₀ = {n(p['y0'])}, y∞ = {n(p['y_inf'])} y k_y = {n(p['k_y'])}.")
        + _y_inf_note_es(R)
        + f" El gas HTC, que es CO₂ biogénico, se calcula como "
        f"g = g₀ + g₁ (log R₀ − 3), con g₀ = {n(p['g0'])} y g₁ = {n(p['g1'])} kg/kg daf; los orgánicos disueltos son "
        f"L = 1 − Y_daf − g. La densificación energética es ED = 1 + d₁ (1 − Y_daf)^d₂ (d₁ = {n(p['d1'])}, "
        f"d₂ = {n(p['d2'])}); d₁ se calibró con los datos de densificación energética de Urbanowska et al. (2020) y "
        f"Mendecka et al. (2020) mediante validación cruzada; el rendimiento energético es EY = Y_daf · ED. Las "
        f"retenciones en el hidrochar son fracciones del elemento alimentado (C_char = min({n(p['C_char_max'])}, "
        f"C_daf·ED); H_char = {n(p['H_char_factor'])}·H_daf; N retenido = {n(p['n_ret'])}; S retenido = "
        f"{n(p['s_ret'])}); el gas HTC es CO₂ y el resto de cada elemento va a los orgánicos disueltos, cuya "
        f"composición en C, H, O, N y S se obtiene por diferencia de cada elemento. Con ella se calculan su DQO teórica, "
        f"con estequiometría CcHhOoNn y N como NH₃, y su HHV (Channiwala y Parikh, 2002). Una "
        f"fracción {n(p['a_ret'])} de las cenizas queda en el hidrochar. La energía de los orgánicos disueltos se "
        f"obtiene por diferencia (E_residuo + ΔH_r = E_hidrochar + E_líquido, con ΔH_r = {n(p['dH_r_MJ_kg'])} "
        f"MJ/kg daf). La fracción r·k_acc (k_acc = {n(p['k_acc'])}) "
        f"de los orgánicos disueltos se reabsorbe en el hidrochar al recircular el agua"
        + ("" if p["b_r"] else "; es el único efecto de la recirculación sobre el hidrochar, porque el aumento de "
           "rendimiento que se observa al recircular procede de esos mismos orgánicos y sumarle un término propio "
           "lo contaría dos veces") + ". La presión es "
        f"p = {n(p['p_margin'])} · p_sat(T), con p_sat según la formulación IAPWS de Wagner y Pruß (2002)."]))
    sec.append(("2.4 Energía e integración térmica", [
        f"El calor sensible de la suspensión es Q_s = (m_w · cp_w + m_ds · cp_b)(T − T₀), con cp_w = {n(p['cp_w'])} "
        f"kJ/kg·K, cp_b = {n(p['cp_b'])} kJ/kg·K y T₀ = {n(p['T0_C'])} °C. Un intercambiador contracorriente de "
        f"capacidades equilibradas recupera ε · Q_s (NTU = ε/(1 − ε); A = NTU · C_min/U con U = {n(p['U_HX'])} "
        f"kW/m²·K) y la aproximación mínima de {n(p['dT_min'])} K impone (1 − ε)(T − T₀) ≥ ΔT_min. Las pérdidas del "
        f"reactor son f_loss · Q_s · (t/30), con f_loss = {n(p['f_loss'])}. El hidrochar se filtra hasta "
        f"una humedad que depende de la severidad, M_f = m_lo + (m_hi − m_lo)·exp[−k_f (log R₀ − 3)] "
        f"(m_hi = {n(p['cake_m_hi'])}, m_lo = {n(p['cake_m_lo'])}, k_f = {n(p['cake_k_f'])}). Esta forma funcional es propia de este estudio, motivada por Funke y Ziegler (2010). "
        f"El hidrochar se seca hasta {n(100 * p['dried_moisture'])} % con una "
        f"eficiencia de {n(p['eta_dry'])} y {n(p['latent_MJ_kg'])} MJ/kg evaporado. La bomba de alta presión consume "
        f"W_p = (m_suspensión/ρ)(p − p₀)/η_p (η_p = {n(p['eta_pump'])}); los equipos auxiliares, "
        f"{n(p['e_aux_kWh_t'])} kWh/t de residuo seco, y el soplante, {n(p['blower_kWh_kg'])} kWh/kg de aire."]))
    sec.append(("2.5 Gasificación, quemador y vapor", [
        f"El hidrochar seco se gasifica con aire a una razón de equivalencia ER = {n(p['ER'])}, con aire "
        f"estequiométrico A_st = 11.53 C + 34.34 (H − O/8) + 4.32 S, y el gas de síntesis se quema con un exceso de "
        f"aire global λ = {n(p['lambda_burner'])}. El rango habitual de ER con aire, 0.20-0.34, es coherente con "
        f"Pandey et al. (2019). La energía del gas es E_syn = CGE · E_hidrochar, "
        f"con CGE = CGE₀ + c_ED·(ED − 1), CGE₀ = {n(p['CGE_0'])} y c_ED = {n(p['c_ED_CGE'])}, acotada a "
        f"[{n(p['CGE_min'])}, {n(p['CGE_max'])}]. CGE₀ y el techo corresponden a CGE medidas con aire en gasificadores autotérmicos (Cerone et al., 2016; Cerone y Zimbardi, 2018; Carmo-Calado et al., 2023). {'Con aire, ningún sólido carbonizado supera la CGE de su biomasa cruda (Gunarathne et al., 2014; Umeda et al., 2019; Kulkarni et al., 2016), así que c_ED = 0. ' if p['c_ED_CGE'] == 0 else 'El término c_ED·(ED − 1) es una opción del usuario: con aire no se ha medido una CGE de hidrochar mayor que la de su biomasa cruda (Gunarathne et al., 2014; Umeda et al., 2019), y las pendientes positivas solo aparecen con vapor y calor externo (Zeng et al., 2021). '}El vapor generado es η_b · E_syn (η_b = {n(p['eta_b'])}). {'El vapor cubre primero el calor del HTC y del secado; el déficit' if p['heat_integration'] == 'internal' else 'Sin integración del calor (heat_integration = none), todo el calor del HTC y del secado proviene de la fuente externa y todo el vapor se exporta como producto; el calor externo'} "
        f"se cubre con {heat}; el excedente se exporta "
        f"{'y se acredita como sustitución de una caldera de gas natural' if p['steam_credit'] else 'sin acreditarse'}"
        f"{' (la Tabla ⟦S:steam⟧ del material suplementario compara ambos casos)' if not R['cfg'].get('case_id') else ''}. "
        f"Las emisiones de combustión son: SO₂ = 2 · S · (1 − s_capt), NOx como NO₂ = (46/14) · N · f_NOx "
        f"(f_NOx = {n(p['f_NOx'])}), CH₄ y N₂O según IPCC (2006), con {n(p['ef_CH4_kg_TJ'])} y {n(p['ef_N2O_kg_TJ'])} "
        f"kg/TJ, y PM2.5 = {n(p['ef_PM_kg_GJ'])} kg/GJ y CO = {n(p['ef_CO_kg_GJ'])} kg/GJ según U.S. EPA (2003) para caldera de madera."]))
    sec.append(("2.6 Efluente líquido", [
        f"El agua de proceso es W = R_w · m_ds. Una fracción r se recircula; el agua de reposición es el agua del "
        f"circuito menos el agua recirculada y la humedad del residuo. La DQO afluente es "
        f"DQO_gen = DQO_th · L · m_daf · (1 − r · k_acc), con DQO teórica DQO_th de {n(R['comp']['streams']['COD_gen_kg_h'] / max(R['comp']['streams']['DOC_kg_h'], 1e-12), 3)} kg O₂/kg en el compromiso, calculada por estequiometría de la composición del líquido. Las cenizas disueltas se disponen como lodo del tratamiento. La eficiencia de tratamiento η_tr "
        f"es la sexta variable de decisión; los consumos de referencia corresponden a una depuración biológica. La electricidad y los reactivos por kg de "
        f"DQO afluente crecen como f(η) = ln[1/(1 − η)]/ln[1/(1 − {n(p['eta_tr_ref'])})], de modo que a "
        f"η = {n(p['eta_tr_ref'])} equivalen a {n(p['e_tr_kWh_kgCOD'])} kWh y {n(p['reagent_USD_kgCOD'])} USD por kg "
        f"de DQO eliminada. La DQO "
        f"eliminada es η · DQO_gen y la base de electricidad y reactivos es DQO_eq = η_ref · f(η) · DQO_gen, con "
        f"W_tr = e_tr · DQO_eq y costo de reactivos = c_r · DQO_eq; en η = η_ref, DQO_eq coincide con la DQO eliminada. "
        f"Un valor η = 0 significa efluente sin tratar: sin electricidad, reactivos ni planta. El CAPEX de la planta escala además con f(η)^{n(p['capex_exp'])}. Esto genera el "
        f"conflicto entre costo y emisiones del efluente, en EP y ecotoxicidad. La ecotoxicidad de agua dulce "
        f"caracteriza los orgánicos residuales con factores USEtox de TRACI 2.2 (U.S. Environmental Protection "
        f"Agency, 2022) para ácido acético ({n(catalog.TRACI['ECOTOX']['cf']['acetic_acid'])}), furfural "
        f"({n(catalog.TRACI['ECOTOX']['cf']['furfural'])}) y fenol ({n(catalog.TRACI['ECOTOX']['cf']['phenol'])}) "
        f"CTUe/kg, ponderados por la especiación f_acids = {n(p['f_acids'])}, f_furans = {n(p['f_furans'])} y "
        f"f_phenolics = {n(p['f_phenolics'])}, que se basa en medidas de otros residuos (Urbanowska et al., 2020; "
        f"Corvalán et al., 2021; Nota ⟦N:spec⟧); por eso el resultado se informa como ECOTOX exploratorio."]))
    sec.append(("2.7 Análisis de ciclo de vida (ACV)", [
        f"Se aplica TRACI 2.1/2.2 (Bare, 2011, 2012; U.S. Environmental Protection Agency, 2022) en siete categorías de impacto: calentamiento global (GWP), "
        f"acidificación (AP), eutrofización (EP), agotamiento del ozono (ODP), material particulado con efectos "
        f"respiratorios (PM2.5), formación de smog y ecotoxicidad de agua dulce. Los factores de GWP, AP, smog, PM y ecotoxicidad son de TRACI 2.2, idénticos a los de 2.1 para estas sustancias; el de eutrofización es de TRACI 2.1, porque TRACI 2.2 lo sustituye por factores espaciales separados para agua dulce y agua marina (Henderson et al., 2021). Las emisiones de primer plano, "
        f"que son combustión, efluente y cenizas, se caracterizan con los factores de la Tabla ⟦S:params⟧ del material suplementario; el segundo plano, "
        f"que incluye electricidad de la red «{g['name']}», camión, gas natural y disposición de cenizas, usa factores por "
        f"unidad; {_grid_methods_es(R)}; el camión ({n(catalog.BACKGROUND['truck']['factors']['GWP'], 3)} kg CO₂-eq/t·km) se calcula con la "
        f"U.S. Life Cycle Inventory Database (National Renewable Energy Laboratory, 2026) y TRACI 2.1; el gas natural se calcula con AP-42 §1.4 (U.S. Environmental Protection Agency, 1998) para la combustión y con "
        f"Khutal et al. (2024) para el GWP de la cadena de suministro ({n(catalog.BACKGROUND['natural_gas']['factors']['GWP'], 3)} kg CO₂-eq/MJ en PCS), "
        f"y la disposición de cenizas en relleno ({n(catalog.BACKGROUND['ash_disposal']['factors']['GWP'], 3)} kg CO₂-eq/t, "
        f"maquinaria del relleno sin el transporte) se calcula también con la U.S. Life Cycle Inventory Database y TRACI 2.1. "
        f"Las emisiones de transporte usan "
        f"t·km de ida con la tortuosidad τ·d. Los resultados se desglosan por etapa: transporte, HTC por calor y electricidad, secado, "
        f"gasificación y combustión, tratamiento de efluentes, emisiones del efluente y crédito de vapor."]))
    sec.append(("2.8 Análisis de costos del ciclo de vida (LCCA)", [
        f"El costo por unidad funcional suma el OPEX, el mantenimiento y el CAPEX anualizado. El OPEX incluye residuo, transporte, agua de reposición, electricidad, calor "
        f"externo, reactivos, cenizas y mano de obra. El transporte del residuo cuesta FC + β·τ·d·k_rt por tonelada "
        f"según Golecha y Gan (2016, Tabla 2 y Ec. 23), con FC = {n(p['transport_fixed_USD_t'])} USD/t, β = {n(p['transport_USD_tkm'])} USD/t·km, "
        f"τ = {n(p['tortuosity'])} y k_rt = {2 if p['transport_roundtrip'] else 1}. El mantenimiento es el {n(100 * p['maintenance_frac'])} % del "
        f"CAPEX por año (Medina-Martos et al., 2020). El CAPEX se anualiza con el factor de recuperación de capital "
        f"CRF = i(1 + i)ⁿ/[(1 + i)ⁿ − 1] (i = {n(100 * p['discount_rate'])} %{_rate_cite(R)}, n = {n(p['lifetime_y'])} años). El "
        f"CAPEX de cinco equipos, que son reactor HTC, intercambiador, gasificador y caldera, filtro y secador y planta de "
        f"efluentes, sigue la regla de escala C = C_ref (S/S_ref)^{n(p['capex_exp'])} con un factor de instalación "
        f"de {n(p['install_factor'])}, el factor de Lang de las plantas de procesamiento de sólidos (Towler y Sinnott, 2022)"
        + "." + _labor_txt(R) + " Los precios locales y los parámetros más influyentes se recogen en la Tabla "
        "⟦T:keypar⟧."]))
    sec.append(("2.9 Optimización multiobjetivo y selección del compromiso", [
        f"Las seis variables de decisión son la temperatura ({nv(b['T_htc_C'][0])}–{nv(b['T_htc_C'][1])} °C), el tiempo "
        f"({nv(b['t_htc_min'][0])}–{nv(b['t_htc_min'][1])} min), la razón agua/biomasa seca "
        f"({nv(b['water_ratio'][0])}–{nv(b['water_ratio'][1])}), la eficacia de recuperación de calor "
        f"({nv(b['heat_recovery'][0])}–{nv(b['heat_recovery'][1])}) y la fracción de agua recirculada "
        f"({nv(b['water_recycle'][0])}–{nv(b['water_recycle'][1])}) y la eficiencia de tratamiento del efluente "
        f"({nv(b['eta_tr'][0])}–{nv(b['eta_tr'][1])}). Los objetivos, ambos a minimizar, son el LCC y "
        f"{o2['label'].lower()} ({R['obj2']}). Se usó NSGA-II (Deb et al., 2002) con población {R['nsga']['pop']}, "
        f"{R['nsga']['gens']} generaciones, cruce binario simulado (η_c = {nv(nd['eta_c'])}, probabilidad "
        f"{nv(nd['pc'])}), mutación polinomial (η_m = {nv(nd['eta_m'])}, probabilidad 1/{len(model.DECISION_NAMES)}), manejo de restricciones "
        f"por dominancia restringida y semilla {opt['seed']}. Se mantiene un archivo "
        f"externo con todas las soluciones factibles evaluadas, se devuelve su conjunto no dominado sin duplicados y "
        f"se aplica un pulido local de una evaluación, con perturbaciones de ±1 % del rango por coordenada; el resultado "
        f"se llama frente no dominado aproximado. La convergencia se evalúa con {len(R['convergence']['seeds']) - 1} "
        f"semillas adicionales, con hipervolumen de referencia común. Las restricciones son la "
        f"aproximación del intercambiador, la coherencia del HHV del líquido, fracciones elementales del líquido ≥ 0, "
        f"HHV implícito de los orgánicos, L ≥ 0, sólidos ≤ 25 %, presión ≤ 50 bar y flujos de agua no negativos. El compromiso se elige con TOPSIS (Hwang y Yoon, 1981) con pesos "
        f"{nv(opt['topsis_weights'][0])} (LCC) y {nv(opt['topsis_weights'][1])} ({R['obj2']}) y la normalización vectorial "
        f"del método original, que divide cada objetivo por la norma euclídea de sus valores en el frente; así conserva las "
        f"diferencias proporcionales, de modo que pesa más el objetivo que varía más en términos relativos. La "
        f"normalización min-max, en cambio, lleva el recorrido de cada objetivo a 0-1 aunque sea pequeño respecto de su "
        f"valor; la Tabla ⟦S:topsis⟧ del material suplementario compara ambas y otros dos juegos de pesos (0.75/0.25 y 0.25/0.75), sin reoptimizar. Con residuo húmedo, la "
        f"suspensión no puede ser más seca que el propio residuo ni recircular más agua de la que falta: el modelo usa "
        f"la razón efectiva Rw ≥ M/(1 − M) y la recirculación efectiva r ≤ 1 − M/[(1 − M)·Rw], y son estos valores "
        f"los que se informan."] + _obj2_text(R)))
    sec.append(("2.10 Incertidumbre y sensibilidad", [
        f"Se realizó un Monte Carlo de {R['mc']['n']} simulaciones en la solución de "
        f"compromiso, con distribuciones triangulares independientes sobre {n_unc} parámetros escalares marcados "
        f"como inciertos. Cada amplitud ± es la fracción del valor tabulado que fija el semirrango de la triangular y es la "
        f"efectivamente muestreada: {mc_amplitude_text(R)} Las fracciones de especiación se muestrean con f_acids = 1 − el resto. Las Tablas ⟦T:keypar⟧ y ⟦S:params⟧ dan, para cada parámetro, el rango muestreado y su ρ de Spearman con cada objetivo. Se reportan media, desviación estándar e intervalo de incertidumbre paramétrica del 95 %, "
        f"calculado con los percentiles 2.5–97.5. Los multiplicadores grid_mult y background_mult son comunes: escalan a la vez "
        f"las siete categorías, con correlación total entre categorías. La sensibilidad global es el coeficiente de correlación de rangos de "
        f"Spearman (1904) entre cada parámetro y los dos objetivos. Cada probabilidad del Monte Carlo se informa con el número de simulaciones factibles y su intervalo de confianza del 95 % de Clopper y Pearson (1934), que solo refleja el error de muestreo; el error estándar de ρ se acota con √(1.06/(n − 3)) (Fieller et al., 1957). Los intervalos solo recogen la incertidumbre de los "
        f"parámetros bajo las distribuciones supuestas; no incluyen la incertidumbre estructural del modelo (forma funcional "
        f"del rendimiento, especiación de los orgánicos del efluente, modelo de gasificación y de tratamiento), que se "
        f"explora con escenarios deterministas. Spearman mide asociación monótona dentro de ese diseño, no causalidad."]))
    sec.append(("2.11 Verificación de consistencia del modelo", [
        "El caso base, situado en el punto medio de los rangos, todo el frente de Pareto y el compromiso se someten a una "
        "verificación de consistencia con comprobaciones separadas. Es una verificación interna, no una comparación con "
        "experimentos: los orgánicos disueltos "
        "y su energía se obtienen por diferencia, de modo que los cierres globales de masa y energía se cumplen por "
        "construcción; las comprobaciones que sí pueden fallar son la coherencia energética (b) y las fracciones "
        "elementales (c). (a) Cierre de cada uno de los elementos C, H, O, N y S: la alimentación se compara con "
        "hidrochar + gas HTC + líquido disuelto, con la masa de cada elemento calculada desde la composición de cada "
        "corriente, con error < 0.1 %. (b) Coherencia energética: el HHV del líquido implícito en el balance "
        "[(E_residuo + ΔH_r − E_hidrochar)/m_líquido] se compara con el HHV de su composición elemental "
        f"(Channiwala y Parikh, 2002), con tolerancia de {n(100 * p['tol_HHV_liq'])} %; esta comprobación puede "
        "fallar y, si lo hace, indica cuál de d₁, d₂, C_char_max, n_ret y s_ret revisar. (c) Las fracciones "
        "elementales del líquido, obtenidas por diferencia de cada elemento, deben ser ≥ 0. (d) Cierre global de "
        "masa, con error < 0.1 %, y de energía, con error < 1 %, con la electricidad, disipada como calor de baja calidad, excluida de "
        "ambos lados y ΔH_r sin entrar como término de entrada. Además: rendimientos entre 0 y 1, EY < 1, HHV de los "
        "orgánicos entre 5 y 30 MJ/kg, presión ≤ 50 bar y caudales no negativos. El agua recirculada se supone "
        "enfriada a la temperatura ambiente, un supuesto conservador porque no se acredita calor adicional."
        + _validation_pointer(R)]))
    if R.get("routes"):
        sec.append(("2.12 Ruta alternativa: gasificación directa", [
            "Para saber si el HTC aporta frente a gasificar el residuo sin pretratamiento, se evalúa una ruta de "
            "gasificación directa con el mismo residuo, ubicación, precios, red eléctrica, gasificador, quemador, caldera "
            "y supuestos de planta. El residuo seco pasa entero al gasificador (rendimiento 1 y densificación energética "
            "1, por lo que la eficiencia de gas frío es CGE₀); no hay gas HTC, suspensión, reactor, intercambiador ni "
            "efluente, y todas las cenizas van al gasificador. En el caso base, toda la humedad se seca térmicamente, sin "
            "desaguado mecánico previo (la sección 3.7 evalúa una prensa de tornillo), hasta la misma humedad de alimentación que el hidrochar, "
            + ("con el vapor de la caldera y, si no basta, con la misma fuente de calor externa que la ruta HTC"
               if p.get("heat_integration", "internal") != "none" else
               "con la misma fuente de calor externa que la ruta HTC (sin integración térmica, como en la ruta HTC)")
            + "; la electricidad auxiliar (manejo, molienda y alimentación) es la misma por tonelada seca. La ruta "
            "no tiene variables de decisión. La incertidumbre se compara con las mismas muestras de Monte Carlo que el "
            "compromiso HTC (números aleatorios comunes), sobre las simulaciones factibles en ambas rutas. Además, ambas "
            f"rutas se evalúan con la humedad del residuo entre {_moist_range(R)} % (misma composición seca y mismo caudal "
            "de sólidos secos; el HTC en las variables de decisión del compromiso, sin reoptimizar); la humedad de cruce "
            "se localiza en una malla de 1 % y se refina por bisección, y su intervalo del 95 % se obtiene repitiendo el "
            "cálculo en cada simulación de Monte Carlo."]))
    if _case(R):
        sec.append(_provenance_section(R, f"2.{len(sec) + 1}"))
    return sec


def _moist_range(R):
    rows = R["routes"]["moisture"]["rows"]
    return f"{_nv(rows[0]['moisture_pct'])} y {_nv(rows[-1]['moisture_pct'])}"


def _ey_split(R):
    """Aclara que la fracción de energía en el hidrochar de la Figura 3 incluye los orgánicos reabsorbidos al
    recircular el agua, mientras que EY = Y_daf · ED es el rendimiento de un solo paso por el reactor."""
    E, ey = R["comp"]["flows"]["energy"], float(R["comp"]["out"]["EY"])
    if E["feed"] <= 0:
        return ""
    tot = 100 * E["hydrochar"] / E["feed"]
    extra = tot - 100 * ey
    if extra < 0.05:
        return ""
    return (f" ({n(100 * ey, 3)} % es el rendimiento energético EY de un paso por el reactor y {n(extra, 2)} "
            f"puntos son orgánicos disueltos reabsorbidos al recircular el agua de proceso)")


def _flows_text(R):
    """Párrafo de los flujos de energía y carbono del compromiso (Figure 3)."""
    fl = R["comp"]["flows"]
    E, C = fl["energy"], fl["carbon"]
    pe = lambda v: n(100 * v / E["feed"], 3) if E["feed"] > 0 else "0"  # noqa: E731
    pc = lambda v: n(100 * v / C["C_feed"], 3) if C["C_feed"] > 0 else "0"  # noqa: E731
    fu = _fu_es(R)
    vap = E["steam"]
    sh_re = 100 * E["steam_reused"] / vap if vap > 0 else 0.0
    sh_ex = 100 * E["steam_export"] / vap if vap > 0 else 0.0
    return (f"La Figura ⟦F:sankey⟧ muestra los flujos de energía y carbono del compromiso. De la energía química del residuo, "
            f"{pe(E['hydrochar'])} % queda en el hidrochar{_ey_split(R)} y {pe(E['effluent_organics'])} % sale con los "
            f"orgánicos disueltos; el vapor generado es {n(vap)} MJ/{fu}, del que {n(sh_re, 3)} % se reutiliza como calor de proceso "
            f"y {n(sh_ex, 3)} % se exporta. Del carbono del residuo, {pc(C['C_flue'])} % sale como CO₂ biogénico en los "
            f"gases de combustión, {pc(C['C_htc_gas'])} % como CO₂ del HTC y {pc(C['C_effluent'])} % con el efluente.")


def _paired_text(R):
    """Comparación pareada del compromiso con el diseño de referencia (Figure 4)."""
    pr, o2 = R["mc"]["paired"], R["obj2"]
    if not pr["available"]:
        return ("Con un único punto de operación no existe un diseño de referencia distinto del compromiso, por lo que no "
                "se realiza la comparación pareada (la Figura ⟦F:mc⟧ muestra solo la distribución del compromiso).")
    pb, md = pr["p_better"], pr["median_diff_pct"]

    def pt(k):
        d = _dprob(R, f"P(compromise lower {k} than reference design)")
        return _prob_es(d) if d else f"{n(100 * pb[k], 3)} %"
    return (f"Con las mismas muestras (números aleatorios comunes), la probabilidad de que el compromiso tenga menor LCC "
            f"que el diseño de referencia, situado en el centro de los rangos de decisión, es {pt('LCC')}, y la de que "
            f"tenga menor {o2}, {pt(o2)}; la mediana de la diferencia es {n(md['LCC'], 3)} % en LCC y "
            f"{n(md[o2], 3)} % en {o2} (Figura ⟦F:mc⟧).")


def _nv(v):
    """Valor de un dato de planta: entero sin decimales si lo es."""
    return f"{int(round(v)):,}".replace(",", " ") if abs(v - round(v)) < 1e-9 else n(v)


def _unit_en(k):
    return "USD" if k == "LCC" else catalog.CATEGORY_INFO[k]["unit"]


def _feed_text(p):
    dry, wet = model.feed_rates(p)
    if p.get("feed_basis", "wet") == "dry":
        return (f"{_nv(round(dry))} kg/h de sólidos secos, es decir {_nv(round(wet))} kg/h de residuo tal como se "
                f"recibe, con {n(p['moisture_pct'])} % de humedad")
    return f"{_nv(round(wet))} kg/h de residuo tal como se recibe ({_nv(round(dry))} kg/h de sólidos secos)"


def _case_study_text(R):
    rows = assumption_rows(R)
    asum = [r for r in rows if r[4]]
    given = [r for r in rows if not r[4]]
    if not asum:
        return ("Los datos de planta (caudal, horas de operación, distancia de acopio, precio del residuo y personal) "
                "son del proyecto evaluado. Su efecto en los resultados se explora con escenarios de caudal y de horas "
                "de operación en el diseño de compromiso (Tabla ⟦S:scale⟧ del material suplementario).")
    def one(k, lab, v, u, j):
        extra = ""
        if k == "feed_kg_h":
            dry, wet = model.feed_rates(R["p"])
            if R["p"].get("feed_basis", "wet") == "dry":
                extra = (f" (equivale a {_nv(round(wet))} kg/h de residuo tal como se recibe, con "
                         f"{n(R['p']['moisture_pct'])} % de humedad)")
        j = j.rstrip(". ").replace(" (Table 5)", " (Tabla ⟦S:scale⟧)")
        end = "" if f"{u}{extra}".endswith(".") else "."
        return f"{lab} = {_nv(v)} {u}{extra}{end} {j[:1].upper() + j[1:]}."
    t = ("El estudio no corresponde a una planta existente, sino a un caso de estudio: una planta hipotética de "
         "referencia. Los datos que solo conoce el operador de una planta se fijan como supuestos declarados. "
         + " ".join(one(k, lab, v, u, j) for k, lab, v, u, _, j in asum))
    if given:
        t += " Son datos del proyecto: " + ", ".join(f"{lab[:1].lower() + lab[1:]} = {_nv(v)} {u}"
                                                      for _, lab, v, u, _, _ in given) + "."
    return t + (" El efecto de la escala y del régimen de operación se analiza con escenarios de caudal y de horas "
                "en el diseño de compromiso (Tabla ⟦S:scale⟧ del material suplementario).")


def _results(R):
    c, base = R["comp"]["out"], R["base"]["out"]
    mc = R["mc"]["stats"]
    fu, o2, ob = _fu_es(R), R["obj2"], _obj2(R)
    F = R["front"]["F"]
    bal = R["balance"]
    sec = []
    allbal = bal["base"]["closed"] and bal["front"]["closed"] and bal["compromise"]["closed"]
    sec.append(("3.1 Cierre de balances", [
        f"Los balances {'cerraron' if allbal else 'NO cerraron'} en el caso base, en los {len(F)} puntos del frente "
        f"de Pareto y en el compromiso. El error máximo de masa fue {n(max(bal['base']['mass_error_pct'], bal['front']['mass_error_pct'], bal['compromise']['mass_error_pct']), 3)} %, "
        f"con umbral de 0.1 %, y el de energía {n(max(bal['base']['energy_error_pct'], bal['front']['energy_error_pct'], bal['compromise']['energy_error_pct']), 3)} %, "
        f"con umbral de 1 %. En el compromiso, las entradas de masa suman {n(R['comp']['streams']['mass_in_kg_h'])} kg/h "
        f"y las salidas {n(R['comp']['streams']['mass_out_kg_h'])} kg/h; las de energía, "
        f"{n(R['comp']['streams']['energy_in_MJ_h'])} y {n(R['comp']['streams']['energy_out_MJ_h'])} MJ/h."
        + _hhv_dev_txt(R)]))
    hs = []
    for cat in catalog.CATEGORIES:
        s, pct = _dominant(R, cat)
        hs.append(f"{catalog.CATEGORY_INFO[cat]['label'].lower()}: {catalog.STAGE_LABELS_ES[s].lower()} "
                  f"({n(pct, 3)} %)")
    sec.append(("3.2 Caso base y puntos críticos por etapa", [
        f"En el caso base, en el punto medio de los rangos (T = {n(R['base']['x'][0])} °C, t = {n(R['base']['x'][1])} min, "
        f"razón agua/biomasa = {n(R['base']['x'][2], 3)}, ε = {n(R['base']['x'][3], 3)}, r = "
        f"{n(R['base']['x'][4], 3)}, η_tr = {n(R['base']['x'][5], 3)}) el LCC es {n(base['LCC'])} USD/{fu} y el {o2} {n(base[o2])} "
        f"{ob['unit']}/{fu}; el rendimiento de hidrochar es {n(base['Y_daf'], 3)} kg/kg daf y el rendimiento "
        f"energético {n(base['EY'], 3)}.",
        f"En el compromiso, la etapa dominante de cada categoría es: " + "; ".join(hs) + " (Figura ⟦F:hotspots⟧)."]))
    s_gwp, p_gwp = _dominant(R, "GWP")
    sec.append(("3.3 Frente de Pareto", [
        f"NSGA-II encontró un frente no dominado aproximado de {len(F)} soluciones factibles tras "
        f"{R['nsga']['evaluations']} evaluaciones. El hipervolumen es {n(R['nsga']['hv'])}, con punto de referencia igual "
        f"al máximo más 0.1 veces el rango de cada objetivo. El hipervolumen con referencia común de "
        f"{len(R['convergence']['hv'])} corridas con semillas {R['convergence']['seeds'][0]}–"
        f"{R['convergence']['seeds'][-1]} varía {n(100 * (R['convergence']['hv_rel_variation'] or 0), 2)} % "
        f"según (máx − mín)/media, indicador de convergencia" + _conv_detail(R, o2, ob, fu) + f". El LCC del frente va de {n(F[:, 0].min())} a {n(F[:, 0].max())} USD/{fu} y el {o2} de "
        f"{n(F[:, 1].min())} a {n(F[:, 1].max())} {ob['unit']}/{fu} (Figura ⟦F:pareto⟧; Tabla ⟦T:pareto⟧). La solución de menor LCC "
        f"tiene {o2} = {n(F[R['front']['idx_min_f1'], 1])} y la de menor {o2} tiene LCC = "
        f"{n(F[R['front']['idx_min_f2'], 0])}."]))
    ab = R["active_bounds"]
    sec[-1][1].append(
        ("En el frente, " + _and_list([f"{_DEC_ES.get(d['variable'], (d['variable'], ''))[0]} queda en su "
                    f"{'mínimo' if d['side'] == 'lower' else 'máximo'} ({n(d['bound'], 4)}"
                    f"{_DEC_ES.get(d['variable'], ('', ''))[1]}; {n(100 * d['fraction'], 3)} %)" for d in ab])
         + "; un límite activo hace que el óptimo dependa del rango elegido.") if ab else "Ninguna variable de decisión está en un límite activo.")
    sec[-1][1].extend(_bound_text(R))
    sec[-1][1].extend(_bound_causes_txt(R))
    dg = R["degeneracy"]
    if dg.get("fixed_point"):
        sec[-1][1].append("Todos los rangos de decisión están fijos, en un caso de validación de un solo punto de operación; no hay "
                          "optimización, el frente tiene una solución y el compromiso TOPSIS es ese punto; la incertidumbre "
                          "por Monte Carlo y los balances sí se evalúan en él.")
    elif dg["degenerate"]:
        rho = ("no definible: un objetivo es constante" if dg["spearman_f1_f2"] is None
               else f"ρ = {n(dg['spearman_f1_f2'], 3)}")
        sec[-1][1].append(
            f"En el dominio explorado los objetivos no están en conflicto significativo: el frente tiene "
            f"{dg['n_distinct']} soluciones distintas y un rango relativo de {n(100 * dg['range_rel_f1'], 2)} % en LCC "
            f"y {n(100 * dg['range_rel_f2'], 2)} % en {o2}; la correlación de Spearman entre ambos objetivos en "
            f"{dg.get('n_space_samples', 0)} diseños factibles muestreados al azar en el espacio de decisión es {rho}. Una sola configuración casi minimiza ambos objetivos, por lo que el "
            f"compromiso TOPSIS que sigue no debe interpretarse como un intercambio entre costo y ambiente.")
    xc = R["comp"]["x"]
    sec.append(("3.4 Solución de compromiso (TOPSIS)", [
        f"TOPSIS, con pesos {nv(R['cfg']['optimization']['topsis_weights'][0])} y "
        f"{nv(R['cfg']['optimization']['topsis_weights'][1])}, selecciona T = {xc[0]:.1f} °C, t = {xc[1]:.1f} min, "
        f"razón agua/biomasa efectiva = {xc[2]:.2f}, ε = {xc[3]:.3f}, r efectiva = {xc[4]:.3f} y η_tr = {xc[5]:.3f}. Con ello el LCC es "
        f"{n(c['LCC'])} USD/{fu} y el {o2} {n(c[o2])} {ob['unit']}/{fu}; el rendimiento de hidrochar es "
        f"{n(c['Y_daf'], 3)} kg/kg daf, con densificación energética {n(c['ED'], 3)} y rendimiento energético "
        f"{n(c['EY'], 3)}. Por hora de operación, el compromiso cuesta {n(c['LCC_h'])} USD/h y emite "
        f"{n(c['GWP_h'])} kg CO₂-eq/h. El CO₂ biogénico es {n(c['CO2_bio_kg_h'])} kg/h y no se contabiliza en el GWP."
        + _thermal_txt(R) + _front_water_text(R)
        + (" La Tabla ⟦S:topsis⟧ compara este compromiso con los de otras normalizaciones y pesos de TOPSIS."
           if (R.get("topsis_sens") and len(R["front"]["F"]) > 1) else ""),
        _lcc_text(R),
        _flows_text(R)]))
    sec.append(("3.5 Incertidumbre (Monte Carlo)", [
        f"Con {R['mc']['n']} simulaciones, el LCC del compromiso tiene media {n(mc['LCC']['mean'])} USD/{fu}, "
        f"DE {n(mc['LCC']['sd'])} e intervalo de incertidumbre paramétrica del 95 % de {n(mc['LCC']['p2_5'])} a {n(mc['LCC']['p97_5'])}, y el {o2} "
        f"media {n(mc[o2]['mean'])} {ob['unit']}/{fu}, DE {n(mc[o2]['sd'])} e intervalo de incertidumbre paramétrica del 95 % de {n(mc[o2]['p2_5'])} a "
        f"{n(mc[o2]['p97_5'])} (Tabla ⟦T:mc⟧)." + (
            f" {n(100 * R['mc']['infeasible_frac'], 3)} % de las simulaciones incumple alguna restricción física"
            f" y se excluye de los estadísticos ({R['mc'].get('n_used', R['mc']['n'])} simulaciones válidas)."
            if R["mc"]["infeasible_frac"] > 0 else "") + _regime_txt(R) + _ci_vs_front(R),
        _paired_text(R)]))
    sens = R["sens"]
    top = []
    for out in ("LCC", o2):
        s = sens[out]
        order = s.abs().sort_values(ascending=False).index[:3]
        top.append(f"para {'LCC' if out == 'LCC' else o2}: " + ", ".join(
            f"{catalog.PARAMS[k]['label'] if k in catalog.PARAMS else k} (ρ = {n(s[k], 3)})" for k in order))
    sec.append(("3.6 Sensibilidad global (Spearman)", [
        "Los tres parámetros con mayor |ρ| de Spearman son, " + "; ".join(top) + " (Figura ⟦F:tornado⟧)."
        + (f" Con n = {_int_es(R['mc'].get('n_used', R['mc']['n']))}, el error estándar aproximado de cada ρ es "
           f"≤ {n(_diag(R)['spearman_se_bound'], 2)}." if _diag(R).get("spearman_se_bound") else "")]))
    rt = R.get("routes")
    if rt:
        o = rt["out"]
        mo = rt["moisture"]

        def nm(k):
            return "el LCC" if k == "LCC" else "el " + k

        def cmp_(k):
            h, d = c[k], o[k]
            unit = f"USD/{fu}" if k == "LCC" else f"{catalog.CATEGORY_INFO[k]['unit']}/{fu}"
            word = "menor" if h < d else "mayor"
            dp = _dprob(R, f"P(HTC lower {k} than direct)")
            pr = (f", y la probabilidad de que el HTC dé menos es {_prob_es(dp)}" if dp else "")
            return f"{nm(k)} es {n(h)} {unit} con HTC frente a {n(d)} con la gasificación directa{pr}"

        def cr_(k):
            cr, mx = mo["crossover_pct"][k], (mo.get("mc") or {}).get(k) or {}
            if cr is None:
                return f"para {nm(k)} no hay cruce entre 10 y 90 %"
            t = (f"para {nm(k)}, el HTC es preferible por {'encima' if mo['htc_better_above'][k] else 'debajo'} de "
                 f"{n(cr, 3)} % de humedad")
            if mx.get("p2_5") is not None:
                t += (f" (intervalo del 95 % de Monte Carlo {n(mx['p2_5'], 3)}–{n(mx['p97_5'], 3)} %; hay cruce en el "
                      f"{_share(100 * mx['frac_with_crossover'])} % de las simulaciones"
                      + ("; en el resto no hay cruce entre 10 y 90 %, de modo que el intervalo solo describe las "
                         "simulaciones con cruce" if mx["frac_with_crossover"] < 0.995 else "") + ")")
            if len(mo["crossings"][k]) > 1:
                t += (f"; la diferencia cambia de signo {len(mo['crossings'][k])} veces, en "
                      + ", ".join(n(x["moisture_pct"], 3) for x in mo["crossings"][k]) + " %")
            return t
        cr_txt = "; ".join(cr_(k) for k in rt["keys"])
        ss = mo.get("direct_ext_heat_from_pct")
        ss_txt = (f" Por encima de {n(ss, 3)} % de humedad, el gas de síntesis de la ruta directa deja de cubrir el calor "
                  "de secado y hace falta calor externo; por eso los cruces del LCC y del GWP quedan cerca de esa humedad "
                  "y dependen sobre todo de la fuente y el precio del calor externo y de la eficiencia de gas frío, de la "
                  "caldera y del secador, más que del residuo."
                  if ss is not None else "")
        ha_txt = ""
        ha = rt.get("heat_alt")
        if ha:
            src_es = {"electricity": "electricidad", "natural_gas": "gas natural"}
            qd, qh = rt["streams"]["Q_ext_MJ_h"], R["comp"]["streams"]["Q_ext_MJ_h"]
            who = ("la ruta directa" if qd > 1e-6 and qh <= 1e-6 else "el HTC" if qh > 1e-6 and qd <= 1e-6
                   else "ambas rutas" if qd > 1e-6 else None)

            def alt_(k):
                h, d = ha["htc"][k], ha["direct"][k]
                return f"{nm(k)} es {n(h)} con HTC frente a {n(d)} con la gasificación directa"

            def acr_(k):
                cr = ha["moisture"]["crossover_pct"].get(k)
                if cr is None:
                    return f"{nm(k)}, sin cruce entre 10 y 90 %"
                return (f"{nm(k)}, con el HTC preferible por {'encima' if ha['moisture']['htc_better_above'][k] else 'debajo'} "
                        f"de {n(cr, 3)} %")
            flip = [k for k in rt["keys"] if (c[k] < o[k]) != (ha["htc"][k] < ha["direct"][k])]
            ha_txt = (f" El calor externo del caso base es {src_es[ha['base_source']]}"
                      + (f" y solo lo usa {who}" if who else "")
                      + f"; con {src_es[ha['source']]} como fuente de calor externo y el mismo diseño, "
                      + "; ".join(alt_(k) for k in rt["keys"])
                      + f" (Tabla ⟦T:routes⟧). Los cruces de humedad pasan a: " + "; ".join(acr_(k) for k in rt["keys"]) + "."
                      + (" La comparación cambia de signo en " + ", ".join(nm(k) for k in flip)
                         + (": la preferencia por una ruta en esos indicadores" if len(flip) > 1 else
                            ": la preferencia por una ruta en ese indicador") + " depende de la fuente de calor externo."
                         if flip else " Ningún indicador cambia de signo con la fuente de calor externo."))
        st = rt["streams"]
        sec.append(("3.7 HTC + gasificación frente a gasificación directa", [
            f"Con la humedad del caso ({_nv(rt['case_moisture_pct'])} %), " + "; ".join(cmp_(k) for k in rt["keys"])
            + f" (Tabla ⟦T:routes⟧). La ruta directa evapora {n(st['m_evap_kg_h'])} kg/h de agua en el secador, frente a "
            f"{n(R['comp']['streams']['m_evap_kg_h'])} kg/h del hidrochar filtrado, y necesita {n(st['Q_ext_MJ_h'])} MJ/h "
            f"de calor externo (HTC: {n(R['comp']['streams']['Q_ext_MJ_h'])} MJ/h); no genera efluente.",
            f"Según la humedad del residuo (Figura ⟦F:routes⟧): {cr_txt}." + ss_txt + _moist_prob_txt(R)
            + _breakeven_txt(R) + ha_txt]
            + [_press_txt(R) if rt.get("press") else
               "La ruta directa seca térmicamente toda la humedad, sin desaguado mecánico previo (por ejemplo, con prensa "
               "de tornillo), lo que eleva su calor de secado en los residuos húmedos y desplaza el cruce hacia humedades "
               "menores."] + ([_yield_scen_txt(R)] if R.get("yield_scen") else [])))
    return sec


def _ci_vs_front(R):
    """Compara la amplitud de los intervalos del Monte Carlo con el recorrido de cada objetivo a lo largo del frente."""
    mc, F, o2, fu = R["mc"]["stats"], np.asarray(R["front"]["F"]), R["obj2"], _fu_es(R)
    if len(F) < 2:
        return ""
    w1, w2 = mc["LCC"]["p97_5"] - mc["LCC"]["p2_5"], mc[o2]["p97_5"] - mc[o2]["p2_5"]
    r1, r2 = F[:, 0].max() - F[:, 0].min(), F[:, 1].max() - F[:, 1].min()
    if w1 <= 0 or w2 <= 0 or r1 <= 0 or r2 <= 0:
        return ""
    u2 = _obj2(R)["unit"]
    t = []
    if w1 > r1:
        t.append(f" El intervalo del LCC ({n(w1, 3)} USD/{fu} de amplitud) es más ancho que todo el recorrido del "
                 f"frente ({n(F[:, 0].min())}–{n(F[:, 0].max())} USD/{fu}): la incertidumbre de los parámetros pesa más "
                 f"que la diferencia de costo entre soluciones. Esa incertidumbre es en gran parte común a los diseños "
                 f"comparados (véase la comparación pareada), por lo que afecta sobre todo al nivel absoluto del costo "
                 f"y menos a la diferencia entre diseños.")
    if r2 > w2:
        t.append(f" En cambio, la reducción de {o2} a lo largo del frente ({n(F[:, 1].max())} a {n(F[:, 1].min())} "
                 f"{u2}/{fu}) es {n(r2 / w2, 2)} veces la amplitud de su intervalo, por lo que esa mejora se mantiene "
                 f"pese a la incertidumbre.")
    return "".join(t)


def _y(items):
    items = list(items)
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " y " + items[-1]


_DEC_ES = {"T_htc_C": ("la temperatura del HTC", " °C"), "t_htc_min": ("el tiempo de residencia", " min"),
           "water_ratio": ("la razón agua/biomasa", ""), "heat_recovery": ("la eficacia de recuperación de calor ε", ""),
           "water_recycle": ("la fracción de agua recirculada r", ""),
           "eta_tr": ("la eficiencia del tratamiento de efluentes η_tr", "")}


def _pct(a, b):
    return f"{'+' if b >= a else '−'}{n(abs(100 * (b - a) / a), 2)} %" if a else "n.d."


def _obj2_text(R):
    """Justificación del segundo objetivo con el conflicto medido en la muestra de diseños factibles."""
    oc = R.get("objective_conflict") or {}
    g, e, o2 = oc.get("GWP"), oc.get("ECOTOX"), R["obj2"]
    if not g or not e or g["spearman_lcc"] is None or e["spearman_lcc"] is None:
        return []

    def desc(k, d):
        return (f"ρ = {d['spearman_lcc']:.2f} con el LCC; su conjunto no dominado tiene {d['n_nondominated']} "
                f"soluciones y abarca {100 * d['range_rel_lcc']:.3g} % del LCC")

    other = "GWP" if o2 == "ECOTOX" else "ECOTOX"
    a, b = oc[o2], oc[other]
    txt = (f"El segundo objetivo se eligió según su conflicto con el costo, medido en los {g['n_samples']} diseños "
           f"factibles de una muestra uniforme del espacio de decisión: {o2} ({desc(o2, a)}) frente a "
           f"{other} ({desc(other, b)}).")
    if o2 == "ECOTOX" and g["spearman_lcc"] > 0 and g["degenerate"]:
        s_gwp, p_gwp = _dominant(R, "GWP")
        why = (f" El {p_gwp:.0f} % del GWP del compromiso procede del tratamiento de efluentes, que también cuesta: "
               f"tratar más DQO sube a la vez el LCC y el GWP y baja la ecotoxicidad." if s_gwp == "effluent_treatment"
               else f" La etapa con más GWP en el compromiso es «{catalog.STAGE_LABELS_ES[s_gwp].lower()}» "
                    f"({p_gwp:.0f} %).")
        txt += (" El GWP está alineado con el LCC: los diseños más baratos son también los de menor GWP y su frente "
                "de Pareto es degenerado." + why + " La ecotoxicidad, en cambio, entra en conflicto con el costo y "
                "define un intercambio real. El GWP se informa igualmente en el compromiso y en el Monte Carlo.")
    elif o2 == "ECOTOX" and g["spearman_lcc"] > 0:
        txt += (" El GWP sube con el LCC, de modo que los diseños más baratos son también los de menor GWP y no "
                "definen un intercambio con el costo; la ecotoxicidad sí lo define y por eso es el segundo objetivo. "
                "El GWP se informa igualmente en el compromiso y en el Monte Carlo.")
    elif o2 == "GWP" and g["degenerate"]:
        txt += (" Con estos datos el GWP casi no entra en conflicto con el LCC y el compromiso TOPSIS no representa "
                "un intercambio real; la ecotoxicidad sería un segundo objetivo más informativo.")
    return [txt]


def _bound_text(R):
    """Frases de 3.3 que explican cada límite activo con el propio modelo: el compromiso con esa variable llevada al
    límite opuesto y el resto fijo (pipeline.bound_effects)."""
    be = R.get("bound_effects") or []
    if not be:
        return []
    fu, o2, ob = _fu_es(R), R["obj2"], _obj2(R)
    out = []
    for e in be:
        lab, u = _DEC_ES[e["variable"]]
        a, b = e["at"], e["other"]
        txt = (f"Con el resto del compromiso fijo, llevar {lab} de {e['bound']:g}{u} a {e['other_bound']:g}{u} "
               f"{'sube' if b['LCC'] >= a['LCC'] else 'baja'} el LCC de {n(a['LCC'])} a {n(b['LCC'])} USD/{fu} "
               f"({_pct(a['LCC'], b['LCC'])}) y {'sube' if b[o2] >= a[o2] else 'baja'} el {o2} de {n(a[o2])} a "
               f"{n(b[o2])} {ob['unit']}/{fu} ({_pct(a[o2], b[o2])})")
        det = []
        if abs(b["EY"] - a["EY"]) > 1e-3:
            why = (": pierde más masa de la que gana en poder calorífico"
                   if e["variable"] in ("T_htc_C", "t_htc_min") and b["EY"] < a["EY"] else "")
            det.append(f"el rendimiento energético del hidrochar {'baja' if b['EY'] < a['EY'] else 'sube'} de "
                       f"{n(a['EY'], 3)} a {n(b['EY'], 3)} (el de masa, de {n(a['Y_daf'], 3)} a "
                       f"{n(b['Y_daf'], 3)} kg/kg daf{why})")
        for k, nom in (("Q_htc_MJ_FU", "el calor del HTC"), ("Q_dry_MJ_FU", "el calor de secado")):
            if a[k] and abs(b[k] - a[k]) > 0.01 * abs(a[k]):
                det.append(f"{nom} {'sube' if b[k] > a[k] else 'baja'} de {n(a[k])} a {n(b[k])} MJ/{fu}")
        if det:
            txt += "; " + _y(det)
        if not b["feasible"]:
            txt += "; además, ese diseño incumple una restricción física"
        out.append(txt + ".")
    sev = [e for e in be if e["variable"] in ("T_htc_C", "t_htc_min") and e["side"] == "lower"]
    worse = [e for e in sev if e["other"]["LCC"] > e["at"]["LCC"] and e["other"][o2] > e["at"][o2]]
    if sev and len(worse) == len(sev):
        dry = any(e["other"]["Q_dry_MJ_FU"] < e["at"]["Q_dry_MJ_FU"] for e in sev)
        out.append("Así, en la solución de compromiso, la menor severidad del rango explorado da menos LCC y menos " + o2 + " a la vez"
                   + (", aunque una severidad mayor mejora la deshidratación del hidrochar y reduce el secado: ese "
                      "ahorro no compensa la pérdida de hidrochar ni el mayor calor del HTC" if dry else "")
                   + ". Como el óptimo queda en el borde del dominio, el resultado indica la dirección (menor "
                   "severidad) y no un óptimo interior; condiciones más suaves que el límite inferior quedan fuera "
                   "del dominio explorado y no se evalúan.")
    mt = R.get("min_lcc_T")
    if mt:
        a, b = mt["at"], mt["lower"]
        d = 100 * (b["LCC"] - a["LCC"]) / a["LCC"]
        out.append(f"La dirección no se cumple en todo el frente: en el extremo de menor LCC la temperatura es "
                   f"interior ({n(a['T'])} °C, con R_w = {n(mt['x'][2], 3)} y r = {n(mt['x'][4], 3)}). Con ese diseño a "
                   f"{n(b['T'])} °C, la humedad de la torta filtrada pasa de {n(100 * a['cake_moisture'])} a "
                   f"{n(100 * b['cake_moisture'])} %, el calor de secado de {n(a['Q_dry_MJ_FU'])} a "
                   f"{n(b['Q_dry_MJ_FU'])} MJ/{fu} y el LCC de {n(a['LCC'])} a {n(b['LCC'])} USD/{fu} "
                   f"({'+' if d >= 0 else ''}{n(d, 2)} %)"
                   + (": en ese extremo el LCC es casi indiferente a la temperatura." if abs(d) < 1 else "."))
    return out


def _steam_text(R, stm):
    """Párrafo de la sección 3.9: el mismo diseño con y sin crédito por el vapor exportado (expansión del sistema)."""
    fu = _fu_es(R)
    rows = {(r["route"], r["credit"]): r for r in stm["rows"]}
    rname = {"htc": "HTC + gasificación", "direct": "de gasificación directa"}
    unit = {k: ("USD" if k == "LCC" else catalog.CATEGORY_INFO[k]["unit"]) for k in stm["keys"]}
    par = []
    pr_ = (R.get("routes") or {}).get("press")
    for route in dict.fromkeys(r["route"] for r in stm["rows"]):
        a, b = rows[(route, False)], rows[(route, True)]
        if a["Q_exp_MJ_FU"] <= 0:
            par.append(f"La ruta {rname[route]} no exporta vapor, así que el crédito no la cambia"
                       + (f" (con la prensa de la sección 3.7 exportaría {n(pr_['rows']['base']['Q_exp_MJ_h'])}-"
                          f"{n(pr_['rows']['no_loss']['Q_exp_MJ_h'])} MJ/h)." if route == "direct" and pr_ else "."))
            continue
        alt = a if stm["base_credit"] else b       # el caso que no está en el texto principal
        par.append(f"La ruta {rname[route]} exporta {n(a['Q_exp_MJ_FU'])} MJ de vapor por {fu}; "
                   + ("sin el crédito, " if stm["base_credit"] else "con el crédito (expansión del sistema; ISO "
                                                                     "14044:2006), ")
                   + _y([f"el {k} es {n(alt[k])} {unit[k]}/{fu}" for k in stm["keys"]]) + " (Tabla ⟦S:steam⟧).")
    txt = " ".join(par)
    if ("direct", True) in rows:
        flips = [k for k in stm["keys"]
                 if (rows[("htc", False)][k] < rows[("direct", False)][k]) != (rows[("htc", True)][k] < rows[("direct", True)][k])]
        txt += (" Con el crédito cambia la ruta preferida en " + _y(flips) + "." if flips else
                " El crédito no cambia la ruta preferida en ningún indicador.")
    return [txt]


def _validation_text(R, val):
    """Párrafos de la Tabla S3 del material suplementario (validación frente al estudio publicado del caso)."""
    case = _case(R)
    rows = val["rows"]
    tol = f"{val['tolerance']:g}"
    par = [f"Se comparan {len(rows)} resultados del modelo con los publicados por {val['short']} en la Tabla ⟦S:validation⟧, con la base "
           f"indicada en cada métrica, que puede ser por hora de operación, intensiva o por kg de residuo, y con los parámetros del "
           f"caso cargados en la configuración."]
    if val["modified"]:
        par.append(val["message"] + " Las razones modelo/publicado de la Tabla ⟦S:validation⟧ se informan como referencia y no "
                   "llevan veredicto.")
    else:
        par.append(f"El criterio es que la razón modelo/publicado esté entre 1/{tol} y {tol} en las métricas de magnitud y que, en "
                   f"las métricas de jerarquía, se cumpla el umbral de participación o el orden de etapas. {val['message']}")
        det = [r for r in rows if r.get("detail")]
        if det:
            par.append("Detalle de las métricas de jerarquía: " + "; ".join(
                f"{r['label']}: {r['detail']}, con veredicto {'cumple' if r['within'] else 'NO cumple'}" for r in det) + ".")
    out = [r for r in rows if r["within"] is False and r["ratio"] is not None]
    if out and not val["modified"]:
        par.append("Fuera del factor: " + "; ".join(
            f"{r['label']}: modelo {n(r['circula'])} frente a {n(r['published'])} {r['unit']}, razón "
            f"{n(r['ratio'], 3)}" for r in out) + ".")
    inn = [r for r in rows if r["within"] is True and r["ratio"] is not None]
    if inn:
        par.append("Dentro del factor: " + "; ".join(
            f"{r['label']}: razón {n(r['ratio'], 3)}" for r in inn) + ".")
    nl = [r for r in rows if not r["like_for_like"] or r["within"] is False]
    if nl:
        par.append("Comparabilidad de las métricas señaladas: " + " ".join(
            f"{r['label']}: {r['equivalence']}" for r in nl))
    par.append("Diferencias de alcance entre el estudio publicado y este modelo: " + " ".join(
        f"({i}) {t}" for i, t in enumerate(case["scope_notes"], 1)))
    par.append("Coincidir en una métrica no implica coincidir en sus contribuyentes: la comparación comprueba el "
               "orden de magnitud y la coherencia de los supuestos cargados, no los coeficientes internos del modelo, "
               "que no se ajustan al artículo del caso. La única calibración es la de d₁ y la especiación del efluente "
               "con Urbanowska et al. (2020) y Mendecka et al. (2020), de modo que las métricas de densificación y de "
               "DQO del caso de Urbanowska et al. (2020) no son una comparación independiente.")
    return par


# Nombre del residuo con artículo, para la redacción en español
_RES_ES = {"banana_rachis": "el raquis de banano", "cocoa_pod_husk": "la cáscara de mazorca de cacao",
           "coffee_husk": "la cascarilla de café", "rice_husk": "la cascarilla de arroz",
           "cattle_manure": "el estiércol bovino", "poultry_manure": "la gallinaza",
           "corn_stover": "el rastrojo de maíz", "wheat_straw": "la paja de trigo",
           "sugarcane_bagasse": "el bagazo de caña de azúcar", "benchmark_mix": "la mezcla de residuos de referencia",
           "urbanowska_digestate": "el digestato agrícola", "tpomw_benavente": "el orujo de oliva de dos fases"}


def _res(R, de=False):
    """«el raquis de banano» o, con de=True, «del raquis de banano»."""
    fid = (R["cfg"].get("feedstock") or {}).get("id")
    t = _RES_ES.get(fid) or f"el residuo «{R['feedstock']['name']}»"
    if de:
        t = "del " + t[3:] if t.startswith("el ") else "de " + t
    return t


def _place(R):
    town = (R["cfg"].get("meta") or {}).get("location") or ""
    country = (catalog.LOCATIONS.get(R["cfg"].get("location") or "") or {}).get("country") or ""
    if country and country.split(",")[0].lower() not in town.lower():
        town = f"{town}, {country}" if town else country
    return f" en {town}" if town else ""


def _comparators(R):
    case = _case(R)
    name = _res(R)
    base = f"los estudios de HTC y de gasificación sobre {name[name.index(' ') + 1:]} o sobre residuos de composición parecida"
    return f"{case['short']} y con {base}" if case else base


def _intro_guide(R):
    """Indicaciones CARS con el residuo, el lugar y sus propiedades de la corrida."""
    fs = R["feedstock"]
    pr = fs["props"]
    name, place = _res(R), _place(R)
    moist, ash = pr.get("moisture_pct"), pr.get("ash_pct")
    hum = ""
    if moist is not None:
        hum = (f" Con {n(moist)} % de humedad en base húmeda, {name} se carboniza húmedo y la HTC evita el secado "
               f"previo que exigiría la gasificación directa; use este argumento." if moist >= 50 else
               f" Con {n(moist)} % de humedad en base húmeda, {name} podría gasificarse directamente; justifique "
               f"por qué conviene pasar antes por la HTC, por ejemplo por la densificación energética o por la "
               f"retirada de cenizas solubles.")
    cen = (f" Su contenido de cenizas, {n(ash)} % en base seca, condiciona la gasificación por la aglomeración y "
           f"la escoria; indique cómo lo trata la literatura." if ash is not None and ash >= 10 else "")
    case = _case(R)
    nicho = (f"Por ejemplo, {case['short']} es el estudio de referencia de esta corrida; señale qué le falta, como "
             f"las ecuaciones de balance, el CAPEX o el análisis de incertidumbre, y qué aporta este estudio. "
             if case else "")
    return [
        ("Movimiento 1. Establecer el territorio", [
            f"Indicaciones: (a) producción del cultivo que origina {name}{place}, cantidad de residuo generada y "
            f"cómo se maneja hoy, con datos oficiales del lugar; (b) problemas ambientales y económicos de ese manejo; "
            f"(c) la HTC y la gasificación como vías de valorización de este residuo.{hum}{cen} (d) Uso del ACV según "
            f"ISO 14040/14044 y del costo del ciclo de vida para evaluarlas. Cite fuentes primarias."]),
        ("Movimiento 2. Establecer el nicho", [
            f"Indicaciones: revise los trabajos de HTC, de gasificación y de ACV sobre {name[name.index(' ') + 1:]} y señale lo que no "
            f"resuelven, como la evaluación conjunta de costos e impactos, la optimización de las condiciones de "
            f"operación o la incertidumbre. {nicho}Formule el vacío con evidencia de su propia revisión."]),
        ("Movimiento 3. Ocupar el nicho", [
            f"Indicaciones: declare el objetivo, que es evaluar y optimizar la valorización {_res(R, de=True)}{place} mediante "
            f"HTC acoplada a gasificación, y anuncie la estructura del artículo. Describa en una frase el aporte: "
            f"modelo no lineal abierto, optimización multiobjetivo, incertidumbre y paquete reproducible. No incluya "
            f"resultados."])]


_RES_EN = {"banana_rachis": "banana rachis", "cocoa_pod_husk": "cocoa pod husk", "coffee_husk": "coffee husk",
           "rice_husk": "rice husk", "cattle_manure": "cattle manure", "poultry_manure": "poultry manure",
           "corn_stover": "corn stover", "wheat_straw": "wheat straw", "sugarcane_bagasse": "sugarcane bagasse",
           "benchmark_mix": "a reference residue mixture", "urbanowska_digestate": "agricultural digestate",
           "tpomw_benavente": "two-phase olive mill waste"}
_COUNTRY_EN = {"México": "Mexico", "Perú": "Peru", "España": "Spain", "Arabia Saudí": "Saudi Arabia"}


def _place_en(R):
    """« in Manabí, Ecuador» para el título en inglés (el lugar que escribe el usuario no se traduce)."""
    town = (R["cfg"].get("meta") or {}).get("location") or ""
    country = (catalog.LOCATIONS.get(R["cfg"].get("location") or "") or {}).get("country") or ""
    if country and country.split(",")[0].lower() not in town.lower():
        country = _COUNTRY_EN.get(country, country)
        town = f"{town}, {country}" if town else country
    return f" in {town}" if town else ""


def proposed_title(R):
    """Título propuesto por CIRCULA, en inglés (los autores lo editan). Si la configuración trae meta.title, se usa ese."""
    given = ((R["cfg"].get("meta") or {}).get("title") or "").strip()
    if given:
        return given
    fid = (R["cfg"].get("feedstock") or {}).get("id")
    res = _RES_EN.get(fid) or f"the residue “{R['feedstock']['name']}”"
    pl = _place_en(R)
    # «Valorization» solo si el vapor exportado tiene un uso acreditado; si no, el sistema es un tratamiento
    head = "Valorization" if R["p"].get("steam_credit") else "Treatment"
    return (f"{head} of {res}{pl + ',' if pl else ''} through hydrothermal carbonization and gasification: life "
            f"cycle assessment, life cycle costing and multi-objective optimization")


_FEED_LABEL_EN = {"dry": "Feed rate (dry solids)", "wet": "Feed rate (as received)"}
_FEED_LABEL_ES = {"dry": "Alimentación de residuo (sólidos secos)", "wet": "Alimentación de residuo (tal como se recibe)"}


def assumption_rows(R):
    """Datos de planta (catalog.CASE_ASSUMPTIONS): (nombre, etiqueta, valor, unidad, supuesto?, justificación).
    Es supuesto si el valor de la corrida coincide con el del catálogo; si el usuario lo cambió, es dato del proyecto."""
    rows = []
    for k, just in catalog.CASE_ASSUMPTIONS.items():
        pr, v = catalog.PARAMS[k], float(R["p"][k])
        assumed = abs(v - float(pr["value"])) <= 1e-9 * max(1.0, abs(float(pr["value"])))
        lab = pr["label"]
        if k == "feed_kg_h":            # el valor del catálogo es un supuesto solo en la base por defecto
            basis = R["p"].get("feed_basis", "wet")
            assumed = assumed and basis == catalog.DEFAULTS["process"]["feed_basis"]
            lab = _FEED_LABEL_ES[basis]
        rows.append((k, lab, v, pr["unit"], assumed, just))
    return rows


# Autores fijos de la portada (penúltimo y último). Los anteriores son marcadores que los autores completan.
FIXED_AUTHORS = (
    {"name": "Karime Montes-Escobar", "aff": (
        "Centro de Investigación y Desarrollo en Ciencias de la Ingeniería-CIDCI, Escuela de Ciencias Digitales y "
        "Tecnologías Avanzadas, Facultad de Ingeniería Ciencia y Tecnología, Universidad Bernardo O’Higgins, Santiago "
        "8370993, Chile.",
        "Laboratorio Funcionamiento de Agroecosistemas y Cambio Climático – FAGROCLIM. Departamento de Ciencias "
        "Agrícolas. Facultad de Ingeniería Agrícola. Universidad Técnica de Manabí. Km 15 vía Portoviejo-Santa Ana. "
        "Lodana, 13132. Ecuador."),
     "orcid": "https://orcid.org/0000-0002-9555-0392", "email": "karime.montes@utm.edu.ec"},
    {"name": "Carlos Salas-Macías", "full_name": "Carlos Alfredo Salas-Macías", "corresponding": True, "aff": (
        "Laboratorio Funcionamiento de Agroecosistemas y Cambio Climático – FAGROCLIM. Departamento de Ciencias "
        "Agronómicas. Facultad de Ingenierías Agroambientales. Universidad Técnica de Manabí. Km 15 vía Portoviejo-Santa Ana. "
        "Lodana, 13132. Ecuador.",
        "Centro de Investigación y Desarrollo en Ciencias de la Ingeniería-CIDCI, Escuela de Ciencias Digitales y "
        "Tecnologías Avanzadas, Facultad de Ingeniería Ciencia y Tecnología, Universidad Bernardo O’Higgins, Santiago "
        "8370993, Chile."),
     "orcid": "https://orcid.org/0000-0002-1641-1571", "email": "carlos.salas@utm.edu.ec"},
)
PLACEHOLDER_AUTHORS = ("Autor 1", "Autor 2", "Autor 3", "Autor n")


def title_page_data():
    """Autores con sus superíndices y la lista numerada de afiliaciones (las repetidas comparten número)."""
    affs, authors = [], []
    def idx(a):
        if a not in affs:
            affs.append(a)
        return affs.index(a) + 1
    ph = "[DATO PENDIENTE: afiliación de los autores 1 a n]"
    for name in PLACEHOLDER_AUTHORS:
        authors.append({"name": f"[DATO PENDIENTE: {name.lower()}]", "sup": [idx(ph)],
                        "orcid": "[DATO PENDIENTE: ORCID]", "email": "[DATO PENDIENTE: correo]"})
    for a in FIXED_AUTHORS:
        authors.append({**a, "sup": [idx(x) for x in a["aff"]]})
    return authors, affs


def keywords(R):
    """Palabras clave del manuscrito a partir de la corrida."""
    fid = (R["cfg"].get("feedstock") or {}).get("id")
    r = _RES_ES[fid].split(" ", 1)[1] if fid in _RES_ES else R["feedstock"]["name"].lower()
    kw = [r, "carbonización hidrotermal", "gasificación", "análisis de ciclo de vida",
          "costo del ciclo de vida", "optimización multiobjetivo"]
    if R["obj2"] != "GWP":
        kw[-1] = _obj2(R)["label"].lower()
    return kw


def _guide(R):
    """Esquemas guiados (Introducción CARS, Discusión, Conclusiones) con los valores clave de la corrida."""
    c, mc = R["comp"]["out"], R["mc"]["stats"]
    fu, o2, ob = _fu_es(R), R["obj2"], _obj2(R)
    s_gwp, p_gwp = _dominant(R, "GWP")
    sens = R["sens"]
    t1 = sens["LCC"].abs().sort_values(ascending=False).index[0]
    t2 = sens[o2].abs().sort_values(ascending=False).index[0]
    lab = lambda k: catalog.PARAMS[k]["label"] if k in catalog.PARAMS else k  # noqa: E731
    intro = _intro_guide(R)
    disc = [
        ("4.1 Interpretación de los resultados principales", [
            f"Valores clave: compromiso con LCC = {n(c['LCC'])} USD/{fu}, con intervalo de incertidumbre paramétrica del 95 % de {n(mc['LCC']['p2_5'])} a "
            f"{n(mc['LCC']['p97_5'])}, y {o2} = {n(c[o2])} {ob['unit']}/{fu}, con intervalo de incertidumbre paramétrica del 95 % de {n(mc[o2]['p2_5'])} a "
            f"{n(mc[o2]['p97_5'])}; etapa dominante del GWP: {catalog.STAGE_LABELS_ES[s_gwp].lower()}, "
            f"con {n(p_gwp, 3)} %. Indicaciones: explique por qué esa etapa domina y qué decisiones de diseño lo "
            f"cambiarían."]),
        ("4.2 Compromiso entre costo y ambiente", [
            f"Valores clave: el frente tiene {len(R['front']['F'])} soluciones; el LCC mínimo es "
            f"{n(R['front']['F'][:, 0].min())} USD/{fu} y el {o2} mínimo {n(R['front']['F'][:, 1].min())} "
            f"{ob['unit']}/{fu}. Indicaciones: discuta qué variables del proceso gobiernan el compromiso y el "
            f"costo marginal de reducir el {o2}."]),
        ("4.3 Sensibilidad e incertidumbre", [
            f"Valores clave: parámetro más influyente en el LCC: {lab(t1)} (ρ = {n(sens.loc[t1, 'LCC'], 3)}); en el "
            f"{o2}: {lab(t2)} (ρ = {n(sens.loc[t2, o2], 3)}). Indicaciones: relacione estos parámetros con la "
            f"calidad de sus fuentes (véase la base de los datos en la tabla completa de parámetros del material suplementario) y priorice qué datos medir."]),
        ("4.4 Comparación con la literatura y limitaciones", [
            f"Indicaciones: compare con {_comparators(R)}; "
            "declare las limitaciones del modelo: "
            + ("y₀ y k_y del rendimiento sin calibrar para este residuo (solo y∞ se ajustó con datos publicados, a "
               "200-225 °C y tiempos de 2-24 h; véase Métodos 2.3), "
               if R["feedstock"]["props"].get("y_inf") not in (None, "") else
               "coeficientes de rendimiento sin calibrar con datos propios, ")
            + "especiación supuesta de los orgánicos residuales, costos de referencia indicativos, un solo módulo de "
            "conversión, " + _reagent_txt(R) + _eff_ro_txt(R) + (", y el óptimo en el límite del rango de " + _ab_txt(R) + (", con un solo dato del residuo por debajo de ese límite, que el modelo subestima (sección 2.3)"
                            if R.get("yield_scen") else ", sin datos del residuo por debajo de ese límite")
                            if R.get("active_bounds") else "") + "."])]
    concl = [
        ("5. Conclusiones", [
            f"Indicaciones: (1) responda al objetivo con la cifra principal: compromiso con LCC = {n(c['LCC'])} "
            f"USD/{fu} y {o2} = {n(c[o2])} {ob['unit']}/{fu}; (2) señale el punto crítico ambiental, "
            f"{catalog.STAGE_LABELS_ES[s_gwp].lower()}, y el parámetro más influyente, {lab(t1)}; (3) indique la "
            f"implicación práctica para el contexto local" + _concl_routes_hint(R) + f"; (4) proponga el trabajo futuro, como calibración con datos "
            f"experimentales, USEtox u otros residuos. Sin citas ni resultados nuevos."])]
    return intro, disc, concl


def _hhv_dev_txt(R):
    """3.1: el cierre es exacto por construcción (el líquido cierra el balance); la comprobación independiente es la
    desviación entre el HHV implícito del líquido y el de su composición (sección 2.11)."""
    st = R["comp"]["streams"]
    if "HHV_coh_err" not in st or not st.get("HHV_liq_MJ_kg"):
        return ""
    return (" El cierre es exacto por construcción, porque el líquido disuelto se obtiene por diferencia; la "
            f"comprobación independiente es la coherencia de su HHV: en el compromiso, el implícito en el balance es "
            f"{n(st['HHV_liq_MJ_kg'])} MJ/kg y el de su composición elemental {n(st['HHV_liq_comp_MJ_kg'])} MJ/kg, una "
            f"desviación de {n(100 * st['HHV_coh_err'], 2)} % (tolerancia {n(100 * R['p']['tol_HHV_liq'])} %).")


def _rate_cite(R):
    """Cita de la tasa de descuento local en 2.8 (autor-año de su fuente, si la ubicación la trae)."""
    src, _ = catalog.param_origin("discount_rate", R["p"]["discount_rate"], R["cfg"].get("location"))
    m = re.match(r"([A-ZÁÉÍÓÚ][^()]*?) \((\d{4})\)", str(src))
    return f", tasa usada en la evaluación de proyectos públicos según {m.group(1)} ({m.group(2)})" if m else ""


def _lang_txt(R):
    """Frase de 2.8: el factor de Lang de sólidos es una cota inferior para una planta con suspensión acuosa."""
    p = R["p"]
    if abs(float(p["install_factor"]) - 3.1) > 1e-9:
        return "."
    pm = (R["mc"].get("pm") or {}).get("install_factor") if "install_factor" in R["mc"]["unc_names"] else None
    return (". Como el HTC procesa una suspensión acuosa, el factor de las plantas mixtas de sólidos y fluidos (3.63 en "
            "la misma fuente) sería igual de defendible, de modo que 3.1 es una cota inferior del CAPEX"
            + (f"; el Monte Carlo lo varía ±{_amp(pm)} %." if pm else "."))


def _labor_txt(R, limit=False):
    """Frase de 2.8 sobre el personal cuando se usa el número de trabajadores por defecto; con limit=True, la
    limitación de la Discusión (plantilla mínima para un caudal mayor que el de la referencia)."""
    p = R["p"]
    w = float(p["labor_workers"])
    if abs(w - float(catalog.PARAMS["labor_workers"]["value"])) > 1e-9:
        return ""
    wet = float(model.feed_rates(p)[1])
    if limit:
        return (f"Con {_nv(round(wet))} kg/h tal como se recibe, la plantilla de {w:g} trabajadores es un mínimo y una "
                f"plantilla mayor subiría el LCC." if wet > 2500 else "")
    return (f" La mano de obra es de {w:g} trabajadores equivalentes a tiempo completo, uno por turno, como en Lucian y "
            f"Fiori (2017) para una planta de 2 500 kg/h tal como se recibe.")


def _ecotox_grid_txt(R, mo, keys):
    """Aviso de 3.8: el cruce de humedad del ECOTOX depende del factor de ecotoxicidad de la red si es indicativo."""
    if "ECOTOX" not in keys or mo["crossover_pct"].get("ECOTOX") is None:
        return ""
    gid = R["grid"].get("id")
    known = catalog.GRID_VERIFIED_PROPS.get(gid, []) + catalog.GRID_CALCULATED_PROPS.get(gid, [])
    if "ECOTOX_CTUe_kWh" in known:
        return ""
    return (". El cruce del ECOTOX depende del factor de ecotoxicidad de la electricidad de la red, que es "
            "indicativo, por lo que su posición es orientativa")


def _ng_price_txt(R, ha):
    """Aviso de 3.8: con el precio del gas natural en terminal (sin transporte), la ventaja del gas es optimista."""
    if ha.get("source") != "natural_gas":
        return ""
    lp = ((catalog.LOCATIONS.get(R["cfg"].get("location")) or {}).get("prices") or {}).get("natural_gas_USD_MJ")
    if not lp or "terminal" not in lp["source"] or abs(float(R["p"]["natural_gas_USD_MJ"]) - float(lp["value"])) > 1e-12:
        return ""
    return (f" El precio del gas natural ({n(lp['value'], 3)} USD/MJ) es de venta en terminal y no incluye transporte "
            f"ni distribución hasta la planta, de modo que el LCC con gas natural es optimista para la ruta que más "
            f"calor externo usa.")


def _concl_routes_hint(R):
    """Indicación para Conclusiones: la comparación con la ruta directa depende de los escenarios de 3.8."""
    rt = R.get("routes")
    if not rt:
        return ""
    conds = []
    ha = rt.get("heat_alt")
    if ha:
        src = {"electricity": "electricidad", "natural_gas": "gas natural"}
        conds.append(f"con calor externo de {src.get(ha['base_source'], ha['base_source'])}")
    if rt.get("press"):
        conds.append("sin prensa de tornillo antes del secador de la ruta directa")
    if R.get("yield_scen"):
        conds.append("con el rendimiento del caso base")
    if not conds:
        return ""
    return (", y formule la comparación con la gasificación directa como condicionada: vale " + ", ".join(conds)
            + " (sección 3.7)")


def _reagent_txt(R):
    """Limitación de 4.4: los reactivos del tratamiento del efluente tienen costo pero no inventario en el ACV."""
    c = R["comp"]
    rg, lcc = c["cost_FU"].get("effluent_reagents", 0.0), c["out"]["LCC"]
    txt = ("reactivos del tratamiento del efluente excluidos del ACV (solo entran en el LCC"
           + (f": {n(rg)} USD/{_fu_es(R)}, {n(100 * rg / lcc, 2)} % del LCC del compromiso, con η_tr = "
              f"{n(c['x'][5], 3)}" if rg > 0 and lcc else "")
           + "), lo que subestima los impactos de la ruta HTC, más cuanto mayor es η_tr"
           + (", y favorece al HTC frente a la gasificación directa, que no genera efluente" if R.get("routes") else ""))
    return txt


def _eff_ro_txt(R):
    """Limitación de 4.4: el CAPEX de efluentes, escalado de un tratamiento con ósmosis inversa (catalog.EFF_RO_REF)."""
    c = R["comp"]
    ce, cod = c["capex_USD"].get("effluent_plant", 0.0), c["streams"].get("COD_gen_kg_h", 0.0)
    if ce <= 0 or cod <= 0:
        return ""
    ref, tot = catalog.EFF_RO_REF, sum(c["capex_USD"].values())
    k = (c["cost_FU"]["capex_annualized"] + c["cost_FU"]["maintenance"]) / tot   # USD/FU por USD de CAPEX
    ro = [u * (cod / ref["COD_kg_h"]) ** R["p"]["capex_exp"] for u in ref["USD"]]
    lcc = [c["out"]["LCC"] + (x - ce) * k for x in ro]
    t = (f", un CAPEX de efluentes indicativo de {n(ce / 1e6, 3)} M USD que sería de {n(ro[0] / 1e6, 2)}-{n(ro[1] / 1e6, 3)} M "
         f"si el vertido exigiera ósmosis inversa (escalado de Alkunaydiri et al., 2026), con un LCC del compromiso "
         f"de {n(lcc[0])}-{n(lcc[1])} USD/{_fu_es(R)}")
    rt = R.get("routes")
    if rt:
        d = rt["out"]["LCC"]
        be = ce + (d - c["out"]["LCC"]) / k
        t += (f"; el HTC dejaría de costar menos que la ruta directa ({n(d)} USD/{_fu_es(R)}) con un CAPEX de "
              f"efluentes superior a {n(be / 1e6, 3)} M USD" if be > ce else "")
    return t


def _front_water_text(R):
    """Frase de 3.4 sobre el agua de reposición en el frente (pipeline: front_water)."""
    fw = R.get("front_water")
    if not fw or fw["n_zero_makeup"] < 0.9 * fw["n"]:
        return ""
    todas = "todas" if fw["n_zero_makeup"] == fw["n"] else f"{fw['n_zero_makeup']} de"
    return (f" En {todas} las {fw['n']} soluciones del frente el agua de reposición es nula: la fracción recirculada "
            f"efectiva está en su límite físico, r = 1 − M/[(1 − M)·R_w], pues el agua del circuito es la humedad del "
            f"residuo más el agua recirculada. R_w va de {n(fw['Rw'][0], 3)} a {n(fw['Rw'][1], 3)} y r de "
            f"{n(fw['r'][0], 3)} a {n(fw['r'][1], 3)}: el optimizador sube R_w sobre todo para poder recircular más "
            f"licor, lo que reduce la purga de orgánicos disueltos. Reposición nula no es circuito cerrado: la fracción "
            f"1 − r del licor filtrado sale como efluente tratado y la humedad del residuo basta para reponerla."
            + _rw_bound_txt(R))


def _rw_bound_txt(R):
    """Frase de 3.4 cuando R_w del compromiso está en el máximo de su rango: ese máximo limita r."""
    hi = float(R["cfg"]["process"]["bounds"]["water_ratio"][1])
    xc = R["comp"]["x"]
    if hi <= 0 or abs(float(xc[2]) - hi) > 0.01 * hi:
        return ""
    return (f" En el compromiso, R_w está en el máximo del rango explorado ({n(hi, 3)}), que es un límite activo: "
            f"con reposición nula, ese máximo fija la recirculación efectiva en r = {n(xc[4], 3)}, y un rango de R_w "
            f"más amplio permitiría recircular más licor.")


def _topsis_text(R):
    """Sensibilidad del compromiso a la normalización y a los pesos de TOPSIS (pipeline.topsis_sensitivity)."""
    ts = R.get("topsis_sens")
    if not ts or len(R["front"]["F"]) < 2:
        return ""
    o2, fu = R["obj2"], _fu_es(R)
    rows = ts["rows"]
    if len({r["idx"] for r in rows}) == 1:
        return " El compromiso es el mismo con normalización min-max y con pesos 0.75/0.25 o 0.25/0.75."
    rr = ts["range_ratio"]

    names = ("T", "t", "Rw", "ε", "r", "η_tr")
    X = np.array([r["x"] for r in rows])
    var = [j for j in range(X.shape[1]) if np.ptp(X[:, j]) > 0.01 * max(abs(X[:, j]).max(), 1e-12)]
    fixed = [j for j in range(X.shape[1]) if j not in var]

    span = ("" if None in rr else
            f" En el frente, el {o2} varía un factor {n(rr[1], 2)} y el LCC un factor {n(rr[0], 3)}.")
    fx = [names[j] for j in fixed]
    keep = (" En todos ellos se mantienen " + (", ".join(fx[:-1]) + " y " + fx[-1] if len(fx) > 1 else fx[0]) + "."
            if fixed and var else "")
    oth = [r for r in rows if not r["base"]]
    f1, f2 = [r["f1"] for r in oth], [r["f2"] for r in oth]
    return (span + " Con las otras normalizaciones y pesos, el compromiso se desplaza por el mismo frente de Pareto "
            f"(Figura ⟦F:pareto⟧), con un LCC de {n(min(f1))} a {n(max(f1))} USD/{fu} y un {o2} de {n(min(f2))} a "
            f"{n(max(f2))} {_obj2(R)['unit']}/{fu} (Tabla ⟦S:topsis⟧)." + keep)


def _abstract(R):
    c, mc = R["comp"]["out"], R["mc"]["stats"]
    fu, o2, ob = _fu_es(R), R["obj2"], _obj2(R)
    sens = R["sens"]
    t1 = sens["LCC"].abs().sort_values(ascending=False).index[0]
    t2 = sens[o2].abs().sort_values(ascending=False).index[0]
    lab = lambda k: catalog.PARAMS.get(k, {}).get("label", k)  # noqa: E731
    what = "la valorización" if R["p"].get("steam_credit") else "el tratamiento"
    return (f"Se evaluó {what} {_res(R, de=True)}{_place(R)}{',' if _place(R) else ''} mediante carbonización hidrotermal (HTC) acoplada a "
            f"gasificación, con análisis de ciclo de vida (TRACI 2.1/2.2), costo del ciclo de vida (LCC) y "
            f"optimización multiobjetivo con NSGA-II. Por tonelada de residuo seco ({fu}), el frente de Pareto reúne "
            f"{len(R['front']['F'])} soluciones y la solución de compromiso, seleccionada con TOPSIS, tiene un LCC de "
            f"{n(c['LCC'])} USD/{fu}, con intervalo de incertidumbre paramétrica del 95 % de {n(mc['LCC']['p2_5'])} a "
            f"{n(mc['LCC']['p97_5'])}, y un {o2} de {n(c[o2])} {ob['unit']}/{fu}, con intervalo de incertidumbre "
            f"paramétrica del 95 % de {n(mc[o2]['p2_5'])} a {n(mc[o2]['p97_5'])}"
            + (f"; queda en el límite del rango de {_ab_txt(R)}" if R.get("active_bounds") else "") + "."
            + _abstract_routes(R) + _press_txt(R, short=True)
            + (f" Los parámetros con mayor |ρ| de Spearman son «{lab(t1)}» para el LCC y «{lab(t2)}» para el {o2}."
               if t2 != t1 else f" El parámetro con mayor |ρ| de Spearman es «{lab(t1)}» para el LCC y el {o2}."))


def _ab_txt(R):
    """Variables de decisión en un límite activo del frente, en texto («T (mínimo, 180 °C) y t (mínimo, 30 min)»)."""
    sym = {"T_htc_C": ("T", "°C"), "t_htc_min": ("t", "min"), "water_ratio": ("Rw", ""), "heat_recovery": ("ε", ""),
           "water_recycle": ("r", ""), "eta_tr": ("η_tr", "")}
    parts = []
    for a in R.get("active_bounds") or []:
        s_, u = sym.get(a["variable"], (a["variable"], ""))
        parts.append(f"{s_} ({'mínimo' if a['side'] == 'lower' else 'máximo'}, {nv(a['bound'])}{' ' + u if u else ''})")
    return ", ".join(parts[:-1]) + " y " + parts[-1] if len(parts) > 1 else (parts[0] if parts else "")


def _abstract_routes(R):
    """Frase del resumen con la comparación frente a la gasificación directa (signo de cada indicador)."""
    rt = R.get("routes")
    if not rt:
        return ""
    c, o, fu = R["comp"]["out"], rt["out"], _fu_es(R)
    lo = [k for k in rt["keys"] if c[k] < o[k]]
    hi = [k for k in rt["keys"] if c[k] >= o[k]]
    def lst(ks):
        return ", ".join(ks[:-1]) + " y " + ks[-1] if len(ks) > 1 else ks[0]
    t = " Frente a la gasificación directa del mismo residuo, el HTC "
    if lo:
        t += "reduce " + lst([f"el {k} ({n(o[k])} → {n(c[k])})" for k in lo])
    if hi:
        t += (" pero " if lo else "") + "aumenta " + lst([f"el {k} ({n(o[k])} → {n(c[k])})" for k in hi])
    ha = rt.get("heat_alt")
    if not ha:
        t += f", por {fu}."
    else:
        src = {"electricity": "electricidad", "natural_gas": "gas natural"}
        t += f", por {fu}, con calor externo de {src.get(ha['base_source'], ha['base_source'])}."
        flip = [k for k in rt["keys"] if (c[k] < o[k]) != (ha["htc"][k] < ha["direct"][k])]
        alt = src.get(ha["source"], ha["source"])
        if flip:
            t += (f" Con {alt}, la comparación cambia de signo en " + lst([
                f"el {k} (directa {n(ha['direct'][k])}, HTC {n(ha['htc'][k])})" for k in flip])
                + ": esa preferencia depende de la fuente de calor externo.")
        else:
            t += f" Con {alt}, ningún indicador cambia de signo."
    ys = R.get("yield_scen")
    if ys and any(k in hi for k in ys["keys"]):
        ks_ = [k for k in hi if k in ys["keys"]]
        still = [k for k in ks_ if ys["high"][k] > o[k]]
        t += (" Con un rendimiento más alto a baja severidad, acotado por el único dato medido del residuo aunque "
              "inferior a él (escenario de rendimiento alto), "
              + lst([f"el {k} del HTC baja a {n(ys['high'][k])}" for k in ks_])
              + (", aún por encima de la ruta directa (" + lst([f"{n(o[k])}" for k in still]) + ")" if still else "")
              + ".")
    return t


# ---------------------------------------------------------------------------------------------------------
# Diagnósticos del compromiso en el texto (R["diag"], circula/diagnostics.py)
# ---------------------------------------------------------------------------------------------------------
def _diag(R):
    return R.get("diag") or {}


def _int_es(k):
    return f"{int(k):,}".replace(",", " ")


def _pp(x):
    """Porcentaje para una probabilidad: sin redondear a 0 o 100 lo que no lo es."""
    v = 100 * float(x)
    if v in (0.0, 100.0):
        return f"{v:.0f}"
    if v > 99.5 or v < 0.5:
        return f"{v:.2f}".rstrip("0").rstrip(".")
    return f"{v:.1f}"


def _prob_es(d):
    """Probabilidad del Monte Carlo con su n y su intervalo de Clopper-Pearson del 95 %:
    «69.8 % (1 397 de 2 000; IC 95 %: 67.8–71.9 %)»; 0 de 2 000 da «0 % (0 de 2 000; IC 95 %: 0–0.18 %)»."""
    lo, hi = d["ci95"]
    return (f"{_pp(d['p'])} % ({_int_es(d['k'])} de {_int_es(d['n'])}; IC 95 %: {_pp(lo)}–{_pp(hi)} %)")


def _prob_en(k, n_):
    """Celda de tabla: «69.8 (67.8–71.9)» con el intervalo de Clopper-Pearson del 95 %."""
    from . import diagnostics
    d = diagnostics.prob(int(k), int(n_))
    return f"{_pp(d['p'])} ({_pp(d['ci95'][0])}–{_pp(d['ci95'][1])})"


def _unit_es(R, k):
    return f"USD/{_fu_es(R)}" if k == "LCC" else f"{catalog.CATEGORY_INFO[k]['unit']}/{_fu_es(R)}"


def _dprob(R, label):
    """Probabilidad de R["diag"]["probabilities"] por su etiqueta, o None."""
    return next((d for d in _diag(R).get("probabilities") or [] if d["label"] == label), None)


def _thermal_txt(R):
    """3.4: umbral de autosuficiencia térmica y dominancia débil del compromiso."""
    tt = _diag(R).get("thermal_threshold") or {}
    if not tt.get("self_sufficient") or not tt.get("variables"):
        return ""
    fu = _fu_es(R)
    out = []
    for v in tt["variables"]:
        lab, u = _DEC_ES.get(v["variable"], (v["variable"], ""))
        d = v["delta"]
        same = [k for k in d if k != "LCC" and abs(d[k]) <= 1e-6 * max(1.0, abs(v["out_compromise"][k]))]
        out.append(f"con el resto del diseño fijo, {lab} puede bajar de {n(v['compromise'], 3)}{u} a "
                   f"{n(v['threshold'], 3)}{u} sin que haga falta calor externo; en ese umbral de autosuficiencia "
                   f"térmica el LCC baja {n(abs(d['LCC']), 2)} USD/{fu}"
                   + (f" y {_and_list(['el ' + k for k in same])} no cambia{'n' if len(same) > 1 else ''}" if same else ""))
    t = (f" En el compromiso, el vapor propio cubre todo el calor del HTC y del secado y se exportan "
         f"{n(tt['Q_exp_MJ_FU'])} MJ/{fu}. Ese vapor procede de un exceso de recuperación de calor: " + "; ".join(out) + ".")
    if tt.get("weakly_dominated"):
        t += (" El compromiso está, por tanto, débilmente dominado por el diseño del umbral, que no exporta vapor; "
              "el frente aproximado conserva soluciones de ese tipo porque NSGA-II no distingue la dominancia débil.")
    if tt.get("steam_credit_depends_on_excess") and R.get("steam"):
        t += " El escenario con crédito por el vapor exportado (Tabla ⟦S:steam⟧) depende de ese exceso."
    return t


def _regime_txt(R):
    """3.5: dos regímenes en el Monte Carlo (con y sin calor externo)."""
    mr = _diag(R).get("mc_regime") or {}
    fr = mr.get("frac_external_heat")
    if not fr or not fr["k"] or fr["k"] == fr["n"]:
        return ""
    o2 = R["obj2"]
    ks = list(dict.fromkeys(["GWP", o2]))
    me, ms, det = mr["mean_external_heat"], mr["mean_self_sufficient"], mr["deterministic"]
    return (f" El compromiso necesita calor externo en {_prob_es(fr)} de las simulaciones factibles. En ellas, la "
            f"media " + _and_list([f"del {k} es {n(me[k])} {_unit_es(R, k)}" for k in ks])
            + ", frente a " + _and_list([f"{n(ms[k])}" for k in ks])
            + " en las simulaciones autosuficientes (valor determinista: " + _and_list([f"{n(det[k])}" for k in ks])
            + "). Esa mezcla de dos regímenes explica que las medias del Monte Carlo superen a los valores "
              "deterministas.")


def _moist_prob_txt(R):
    """3.7: probabilidad de que el HTC dé menos en una malla de humedades alrededor del caso."""
    mp = _diag(R).get("moisture_probabilities") or {}
    rows, rt = mp.get("rows") or [], R.get("routes")
    if not rows or not rt:
        return ""
    parts = []
    for k in rt["keys"]:
        ps = [r["p_htc_lower"][k] for r in rows if k in r["p_htc_lower"]]
        if not ps:
            continue
        if all(d["k"] == d["n"] for d in ps):
            parts.append(f"el HTC da menor {k} en todas las simulaciones a todas esas humedades "
                         f"(IC 95 % de cada probabilidad: {_pp(ps[0]['ci95'][0])}–100 %)")
        elif all(d["k"] == 0 for d in ps):
            parts.append(f"la ruta directa da menor {k} en todas las simulaciones a todas esas humedades "
                         f"(IC 95 % de la probabilidad del HTC: 0–{_pp(ps[0]['ci95'][1])} %)")
        else:
            parts.append(f"la probabilidad de que el HTC dé menor {k} es " + _and_list(
                [f"{_prob_es(r['p_htc_lower'][k])} con {_nv(r['moisture_pct'])} %" for r in rows]))
    th = mp.get("thresholds") or {}
    tt = [f"{k}: {n(v['deterministic'], 3)} % y {n(v['mc_median'], 3)} %" for k, v in th.items()
          if v.get("deterministic") is not None and v.get("mc_median") is not None]
    t = (" Con el diseño de compromiso fijo (sin reoptimizar en cada humedad) y la ruta directa como referencia fija, "
         f"en {_and_list([_nv(r['moisture_pct']) + ' %' for r in rows])} de humedad (n = {_int_es(rows[0]['n'])} "
         "simulaciones factibles en ambas rutas): " + "; ".join(parts) + ".")
    if tt:
        t += (" El umbral determinista y la mediana de los cruces del Monte Carlo son magnitudes distintas (el primero "
              "usa los valores tabulados; la segunda resume la distribución de los cruces): " + "; ".join(tt) + ".")
    return t


def _breakeven_txt(R):
    """3.7: factor de segundo plano que cambiaría el signo de la comparación entre rutas."""
    rows = _diag(R).get("background_break_even") or []
    out = []
    for r in rows:
        k = r["category"]
        sh = r["share"]
        dom = "directa" if sh["direct"] >= sh["htc"] else "HTC"
        if r.get("ratio") is not None:
            out.append(f"el {k} de la ruta {dom} procede en un {n(100 * max(sh.values()), 3)} % de la {r['label'] if r['label'] != 'grid electricity' else 'electricidad de la red'}, "
                       f"y la comparación solo cambiaría de signo con un factor de {n(r['break_even'], 2)} {r['unit']}, "
                       f"{n(r['ratio'], 2)} veces el usado ({n(r['value'], 3)})")
        elif r.get("break_even") is not None:
            out.append(f"en el {k}, ningún factor no negativo de la "
                       f"{'electricidad de la red' if r['label'] == 'grid electricity' else r['label']} cambia el signo "
                       "de la comparación")
    if not out:
        return ""
    return " Respecto de los factores de segundo plano: " + "; ".join(out) + "."


_CAUSE_ES = {
    "no_cge_gain": "la eficiencia de gas frío no gana con la densificación energética (c_ED = 0), así que más severidad "
                   "solo pierde masa de hidrochar",
    "cake_moisture_form": "la humedad de la torta sigue la forma funcional de la sección 2.4, que solo mejora "
                          "ligeramente con la severidad",
    "yield_from_logR0_3": "la curva de rendimiento empieza a caer en log R₀ = 3, cerca del mínimo del rango",
    "k_acc_no_saturation": "la recirculación reabsorbe orgánicos en el hidrochar (k_acc) sin saturación ni "
                           "ensuciamiento en el modelo",
    "cheap_water_heating": "calentar el agua adicional cuesta poco, porque el intercambiador recupera la mayor parte de "
                           "ese calor",
}
_SYM_ES = {"T_htc_C": "T", "t_htc_min": "t", "water_ratio": "R_w", "heat_recovery": "ε", "water_recycle": "r",
           "eta_tr": "η_tr"}


def _bound_causes_txt(R):
    """3.3: causa estructural de cada límite activo."""
    rows = _diag(R).get("active_bound_causes") or []
    groups = {}
    for r in rows:
        if r.get("causes"):
            groups.setdefault((r["side"], tuple(r["causes"])), []).append(r)
    if not groups:
        return []
    parts = []
    for (side, causes), rs in groups.items():
        names = _and_list([_SYM_ES.get(r["variable"], r["variable"]) for r in rs])
        where = "" if all(r.get("in_front") for r in rs) else " en el compromiso"
        parts.append(f"{names} queda{'n' if len(rs) > 1 else ''} en su {'mínimo' if side == 'lower' else 'máximo'}"
                     f"{where} porque " + _and_list([_CAUSE_ES.get(c, c) for c in causes]))
    return ["Los límites activos tienen causas estructurales del modelo: " + "; ".join(parts) + "."]


# ---------------------------------------------------------------------------------------------------------
# Discusión: limitaciones (cada supuesto una vez, cuantificado donde se puede)
# ---------------------------------------------------------------------------------------------------------
def _grid_boundary_txt(R):
    """Límites de los factores de la red por categoría y sentido del sesgo."""
    g = R["grid"]
    src = str(g.get("source") or "")
    gid = R["cfg"]["lca"]["grid"]
    gv = catalog.GRID_VERIFIED_PROPS.get(gid, [])
    if "Electricity Baseline" not in src and "USLCI" not in src:
        return ("Los factores de la red de cada categoría proceden de fuentes con límites del sistema distintos "
                "(Tabla ⟦S:params⟧).")
    t = ("Los factores de la red combinan límites distintos: "
         + ("el GWP es el factor oficial de emisión de CO₂ de la generación, sin cadena de suministro ni otros gases, "
            "mientras que el ACV caracteriza el primer plano con los potenciales de TRACI 2.1 (AR4); "
            if "GWP_kgCO2eq_kWh" in gv else "")
         + "el ODP y la ecotoxicidad son de ciclo de vida, con la cadena de suministro de la U.S. Electricity "
           "Baseline ponderada con el mix nacional, y su inventario de metales es incompleto.")
    rows = {r["category"]: r for r in (_diag(R).get("background_break_even") or [])}
    rg, rt = rows.get("GWP"), R.get("routes")
    if rg and rt and "GWP_kgCO2eq_kWh" in gv:
        val = rg["value"] or 1.0
        e_h = rg["share"]["htc"] * R["comp"]["out"]["GWP"] / val
        e_d = rg["share"]["direct"] * rt["out"]["GWP"] / val
        less = "HTC + gasificación" if e_h < e_d else "gasificación directa"
        t += (f" Un GWP de la red solo de generación subestima el de la electricidad, de modo que la comparación es "
              f"conservadora para la ruta que menos electricidad de la red usa ({less}: {n(min(e_h, e_d), 3)} frente a "
              f"{n(max(e_h, e_d), 3)} kWh/{_fu_es(R)}).")
    return t


def _limitations(R):
    p, c = R["p"], R["comp"]
    fu = _fu_es(R)
    props = R["feedstock"]["props"]
    L = []
    # residuo y química
    if not props.get("S_pct"):
        sh = 100 * c["stage_FU"]["AP"].get("gasification", 0.0) / max(sum(abs(v) for v in c["stage_FU"]["AP"].values()), 1e-12)
        L.append(f"El azufre del residuo es nulo (por debajo del límite de detección), así que toda la acidificación "
                 f"de la combustión, {n(sh, 3)} % del AP del compromiso, procede del NOx.")
    L.append("El fósforo y otros elementos que la caracterización del residuo no declara no se inventarían: la "
             "eutrofización solo incluye el NOx y el nitrógeno y la DQO del efluente, por lo que está subestimada.")
    if R["feedstock"]["props"].get("y_inf") not in (None, ""):
        L.append("Solo y∞ se ajustó con datos del residuo, obtenidos en condiciones distintas de las del modelo "
                 "(Nota ⟦N:yinf⟧); y₀ y k_y son generales, y y₀ e y∞ se muestrean de forma independiente aunque se "
                 "ajustaron juntos, lo que ignora su correlación y puede ensanchar el intervalo del rendimiento.")
    if R.get("yield_scen"):
        L.append("El rendimiento del residuo a baja severidad es la principal incertidumbre estructural de la "
                 "comparación entre rutas (escenario de rendimiento alto de la sección 3.7).")
    # efluente
    ce = c["flows"]["carbon"]
    shC = 100 * ce["C_effluent"] / ce["C_feed"] if ce["C_feed"] else 0.0
    L.append(f"El carbono que elimina el tratamiento del efluente y el lodo biológico que genera no se inventarían; "
             f"solo se dispone el lodo de las cenizas disueltas. El efluente lleva {n(shC, 3)} % del carbono del "
             f"residuo antes del tratamiento (η_tr = {n(c['x'][5], 3)}).")
    L.append("La especiación de los orgánicos del efluente procede de residuos de otro tipo (Nota ⟦N:spec⟧), de "
             "modo que la ecotoxicidad del efluente es un ECOTOX exploratorio hasta medir el agua de proceso propia.")
    if (R.get("routes") or {}).get("press"):
        L.append("El líquido prensado de la ruta directa se caracteriza con las fracciones del agua de proceso, con los "
                 "furanos reasignados a ácidos orgánicos; no representa los azúcares, las pectinas ni los polifenoles "
                 "del jugo crudo, y su pérdida de materia orgánica no está medida para este residuo.")
    rg, lcc = c["cost_FU"].get("effluent_reagents", 0.0), c["out"]["LCC"]
    L.append("El ACV y el LCC no tienen los mismos límites: la construcción de la planta y los reactivos del "
             "tratamiento del efluente solo entran en el LCC"
             + (f" (los reactivos, {n(rg)} USD/{fu}, son {n(100 * rg / lcc, 2)} % del LCC del compromiso, con "
                f"η_tr = {n(c['x'][5], 3)})" if rg > 0 and lcc else "")
             + ", lo que subestima los impactos de la ruta HTC, más cuanto mayor es η_tr"
             + (", y favorece al HTC frente a la gasificación directa, que no genera efluente." if R.get("routes") else "."))
    eff = _eff_ro_txt(R)
    if eff:
        L.append("El CAPEX de efluentes" + eff.replace(", un CAPEX de efluentes indicativo de", " es una estimación de", 1)
                 + ".")
    # segundo plano
    L.append(_grid_boundary_txt(R))
    gaps = []
    for key, b in catalog.BACKGROUND.items():
        known = set(b.get("calculated_cats") or []) | set(b.get("literature_cats") or [])
        miss = [k for k in catalog.CATEGORIES if k not in known]
        if miss and not b.get("verified"):
            gaps.append(f"{b['label'].lower()} ({', '.join(miss)})")
    if gaps:
        L.append("Sin factor de fuente abierta, son estimaciones de ingeniería las categorías de segundo plano de "
                 + _and_list(gaps) + "; la ecotoxicidad de la disposición de cenizas no incluye lixiviados.")
    ng = _ng_price_txt(R, (R.get("routes") or {}).get("heat_alt") or {})
    if ng:
        L.append(ng.strip())
    # costos
    src, _st = catalog.param_origin("discount_rate", p["discount_rate"], R["cfg"].get("location"))
    nominal = "nominal" in str(src)
    L.append("Los costos se tratan a precios constantes y los de referencia, de años distintos, no se actualizan a un "
             "año base; " + (f"la tasa de descuento ({n(100 * p['discount_rate'])} %) es una tasa administrativa que sus "
                             "fuentes describen como nominal, y aplicada como real tiende a sobrestimar el costo "
                             "anualizado del capital." if nominal else
                             f"la fuente de la tasa de descuento ({n(100 * p['discount_rate'])} %) no distingue entre "
                             "tasa real y nominal."))
    lang = _lang_txt(R)
    if len(lang) > 2:
        L.append(lang.lstrip(". "))
    lab = _labor_txt(R, limit=True)
    if lab and not any(r[0] == "labor_workers" and r[4] for r in assumption_rows(R)):   # ya declarado en 2.1
        L.append(lab)
    L.append("Los costos de referencia de los equipos son estimaciones de ingeniería, y el modelo tiene un solo módulo "
             "de conversión para cada etapa.")
    if R.get("routes"):
        L.append("Las dos rutas comparten supuestos: el mismo personal; los mismos factores de emisión de partículas y CO "
                 "por unidad de energía alimentada al gasificador; la misma electricidad de molienda, aunque el hidrochar "
                 "es más friable que el residuo fibroso; y la eficiencia de gas frío CGE₀ para el residuo crudo. Tampoco "
                 "se acredita al HTC la retirada de potasio y cenizas solubles, que reduce la aglomeración y la "
                 "escorificación en el gasificador.")
    if R.get("active_bounds"):
        L.append("El óptimo queda en el límite del rango de " + _ab_txt(R)
                 + ("; el único dato del residuo por debajo de ese límite lo subestima el modelo (sección 2.3)."
                    if R.get("yield_scen") else "; no hay datos del residuo por debajo de ese límite."))
    return ("4.1 Limitaciones del estudio", L)


_COST_ES = {"biomass": "la compra del residuo", "transport": "el transporte del residuo", "water": "el agua de reposición",
            "electricity": "la electricidad", "external_heat": "el calor externo",
            "effluent_reagents": "los reactivos del efluente", "ash_disposal": "la disposición de cenizas",
            "labor": "la mano de obra", "maintenance": "el mantenimiento", "capex_annualized": "el CAPEX anualizado",
            "steam_credit": "el crédito de vapor"}
_CAPEX_ES = {"reactor": "el reactor HTC", "heat_exchanger": "el intercambiador", "gasifier_boiler": "el gasificador y la caldera",
             "filter_dryer": "el filtro y el secador", "effluent_plant": "la planta de efluentes"}


def _lcc_text(R):
    """3.4: estructura del LCC y del CAPEX (Tabla ⟦T:lcc⟧)."""
    fu = _fu_es(R)
    def top(cost, lcc, k=3):
        items = sorted(((v, key) for key, v in cost.items() if v > 0), reverse=True)[:k]
        return _and_list([f"{_COST_ES.get(key, key)} ({n(100 * v / lcc, 3)} %)" for v, key in items])
    c = R["comp"]
    cap = c["capex_USD"]
    tot = sum(cap.values())
    big = max(cap, key=cap.get) if cap else None
    t = (f"En el compromiso, las mayores partidas del LCC son {top(c['cost_FU'], c['out']['LCC'])}; el CAPEX "
         f"instalado es {n(tot / 1e6, 3)} M USD, del que {_CAPEX_ES.get(big, big)} supone {n(100 * cap[big] / tot, 3)} %"
         if tot > 0 else f"En el compromiso, las mayores partidas del LCC son {top(c['cost_FU'], c['out']['LCC'])}")
    rt = R.get("routes")
    if rt:
        tot_d = sum(rt["capex_USD"].values())
        t += (f". En la gasificación directa son {top(rt['cost_FU'], rt['out']['LCC'])}, con un CAPEX instalado de "
              f"{n(tot_d / 1e6, 3)} M USD")
    return t + f" (Tabla ⟦T:lcc⟧)."


def _scale_text(R):
    """Nota suplementaria: escenarios de escala y régimen de operación (Tabla ⟦S:scale⟧)."""
    sc = [] if R["cfg"].get("case_id") else (R.get("scale") or [])
    if not sc:
        return []
    fu, o2 = _fu_es(R), R["obj2"]
    b = next((r for r in sc if r["label"] == "Caso base"), sc[0])

    def pct(r, k):
        return n(100 * (r[k] / b[k] - 1), 2) if b[k] else "n.d."
    others = [r for r in sc if r is not b]
    intens = all(abs(r[k] / b[k] - 1) < 0.005 for r in others for k in dict.fromkeys(("GWP", o2)) if b[k])
    return [
        "Con las variables de decisión del compromiso fijas, el LCC respecto del caso base cambia "
        + _y([f"{'+' if r['LCC'] >= b['LCC'] else ''}{pct(r, 'LCC')} % en el escenario "
              f"«{r['label'][:1].lower() + r['label'][1:]}» ({_nv(round(r['t_y']))} t/año"
              + (f", {_nv(round(r['feed_dry_kg_h']))} kg/h de sólidos secos" if r.get("regional") else "") + ")"
              for r in others]) + " (Tabla ⟦S:scale⟧)."
        + (f" El GWP y el {o2} por {fu} no cambian, porque son magnitudes intensivas: la escala solo mueve los "
           "costos." if intens else
           f" El GWP y el {o2} por {fu} cambian {', '.join(pct(r, 'GWP') + ' %' for r in others)} y "
           f"{', '.join(pct(r, o2) + ' %' for r in others)}, respectivamente.")
        + " El CAPEX se reescala con el exponente de cada equipo. El radio de acopio y el personal "
          "se mantienen fijos en todos los escenarios, aunque el radio necesario crece aproximadamente con la raíz "
          "cuadrada del caudal; por eso las economías de escala que muestran estos escenarios son optimistas."
        + "".join(f" El escenario «{r['label'][:1].lower() + r['label'][1:]}» "
                  + catalog.regional_supply(R["cfg"])["text"] + "." for r in others if r.get("regional"))]


def _supp_blocks(R):
    """Bloques del material suplementario: (título, párrafos, [(tipo, clave), ...]). El primer elemento de la lista
    es el que ordena el bloque; los demás son las tablas que el bloque contiene."""
    B = []
    B.append(("Procedencia de las propiedades del residuo", _note_feed(R), [("N", "feed")]))
    if _note_yinf(R):
        B.append(("Ajuste del rendimiento asintótico y∞", _note_yinf(R), [("N", "yinf")]))
    B.append(("Especiación de los orgánicos del efluente", _note_spec(R), [("N", "spec")]))
    B.append(("", [], [("S", "params")]))
    B.append(("", [], [("S", "eq")]))
    sc = _scale_text(R)
    if sc:
        B.append(("Escala y régimen de operación", sc, [("S", "scale")]))
    stm = R.get("steam")
    if stm:
        B.append(("Crédito por el vapor exportado", _steam_text(R, stm), [("S", "steam")]))
    ts = _topsis_text(R)
    if ts and R.get("topsis_sens") and len(R["front"]["F"]) > 1:
        B.append(("Sensibilidad del compromiso a TOPSIS", [ts.strip()], [("S", "topsis")]))
    val = R.get("validation")
    if val:
        B.append((f"Comparación del modelo con {val['short']}", _validation_text(R, val),
                  [("S", "validation")]))
    return B


def narrative_text(R):
    """Texto plano de Métodos y Resultados para el resumen JSON (la interfaz lo muestra en bloques)."""
    def flat(sec):
        return "\n\n".join(f"{h}\n{' '.join(ps)}" for h, ps in sec)
    return {"title": proposed_title(R), "methods": _num(R, flat(_methods(R))), "results": _num(R, flat(_results(R)))}


# ---------------------------------------------------------------------------------------------------------
# Construcción del .docx
# ---------------------------------------------------------------------------------------------------------
def _set_cell_borders(cell, **kw):
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    tcPr = cell._tc.get_or_add_tcPr()
    b = tcPr.find(qn("w:tcBorders"))
    if b is None:
        b = OxmlElement("w:tcBorders")
        tcPr.append(b)
    for edge, val in kw.items():
        el = OxmlElement(f"w:{edge}")
        el.set(qn("w:val"), val)
        el.set(qn("w:sz"), "8")
        el.set(qn("w:space"), "0")
        el.set(qn("w:color"), "000000")
        b.append(el)


def _table_borders(table):
    """Borde horizontal superior e inferior de la tabla; sin bordes verticales ni interiores."""
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    tblPr = table._tbl.tblPr
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        el = OxmlElement(f"w:{edge}")
        on = edge in ("top", "bottom")
        el.set(qn("w:val"), "single" if on else "nil")
        if on:
            el.set(qn("w:sz"), "8")
            el.set(qn("w:space"), "0")
            el.set(qn("w:color"), "000000")
        borders.append(el)
    tblPr.append(borders)


# Marcas que se resaltan en amarillo en el borrador (supuestos y datos pendientes de verificar)
_MARK = re.compile(r"(\[DATO PENDIENTE: [^\]]*\])")     # datos que completan los autores (en amarillo)


def _runs(par, text, size=None, bold=False, italic=False, markup=True):
    """Escribe texto en un párrafo: *cursiva* estilo markdown (si markup) y los [DATO PENDIENTE: …] en amarillo."""
    from docx.enum.text import WD_COLOR_INDEX
    text = _neutral(str(text))
    parts = text.split("*") if markup else [text]
    for i, part in enumerate(parts):
        for k, piece in enumerate(_MARK.split(part)):
            if not piece:
                continue
            r = par.add_run(piece)
            r.italic = italic or (i % 2 == 1)
            r.bold = bold
            if size:
                r.font.size = size
            if k % 2 == 1:
                r.font.highlight_color = WD_COLOR_INDEX.YELLOW


def _orientation(doc, landscape):
    """Abre una sección nueva (en página nueva) en horizontal o en vertical."""
    from docx.enum.section import WD_ORIENT, WD_SECTION
    from docx.shared import Cm
    sec = doc.add_section(WD_SECTION.NEW_PAGE)
    sec.orientation = WD_ORIENT.LANDSCAPE if landscape else WD_ORIENT.PORTRAIT
    long_, short = Cm(29.7), Cm(21.0)
    sec.page_width, sec.page_height = (long_, short) if landscape else (short, long_)
    sec.left_margin = sec.right_margin = Cm(2.5)
    return sec


def _add_table(doc, title, columns, rows, widths_cm=None, font_pt=8, note=None, landscape=False):
    from docx.enum.table import WD_TABLE_ALIGNMENT
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    from docx.shared import Cm, Pt

    if landscape:
        _orientation(doc, True)
    cap = doc.add_paragraph()
    head, _, rest = title.partition(". ")
    r = cap.add_run(head + ". ")
    r.bold = True
    cap.add_run(rest)
    cap.paragraph_format.keep_with_next = True
    t = doc.add_table(rows=1, cols=len(columns))
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    _table_borders(t)
    for j, col in enumerate(columns):
        c = t.rows[0].cells[j]
        c.text = ""
        _runs(c.paragraphs[0], str(col), size=Pt(font_pt), bold=True, markup=False)
        _set_cell_borders(c, bottom="single")
    trPr = t.rows[0]._tr.get_or_add_trPr()
    th = OxmlElement("w:tblHeader")
    th.set(qn("w:val"), "true")
    trPr.append(th)
    for row in rows:
        cells = t.add_row().cells
        for j, v in enumerate(row):
            cells[j].text = ""
            _runs(cells[j].paragraphs[0], str(v), size=Pt(font_pt), markup=False)
    if widths_cm:
        for j, w in enumerate(widths_cm):     # tblGrid: LibreOffice y Word lo usan para el ancho de columna
            t.columns[j].width = Cm(w)
        for row in t.rows:
            for j, w in enumerate(widths_cm):
                row.cells[j].width = Cm(w)
    for row in t.rows:
        for c in row.cells:
            for par in c.paragraphs:
                par.alignment = WD_ALIGN_PARAGRAPH.LEFT
                par.paragraph_format.space_after = Pt(1)
                par.paragraph_format.space_before = Pt(1)
    if note:
        _runs(doc.add_paragraph(), note, size=Pt(font_pt), markup=False)
    else:
        doc.add_paragraph()
    if landscape:
        _orientation(doc, False)
    return t


def _new_document():
    """Documento A4 con Times New Roman 11, texto justificado y todo en negro."""
    from docx import Document
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.oxml.ns import qn
    from docx.shared import Cm, Pt, RGBColor
    doc = Document()
    sec0 = doc.sections[0]
    sec0.page_width, sec0.page_height = Cm(21.0), Cm(29.7)
    sec0.left_margin = sec0.right_margin = Cm(2.5)
    st = doc.styles["Normal"]
    st.font.name = "Times New Roman"
    st.font.size = Pt(11)
    st.paragraph_format.space_after = Pt(6)
    st.paragraph_format.line_spacing = 1.15
    st.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    st.font.color.rgb = RGBColor(0, 0, 0)
    for h in ("Title", "Heading 1", "Heading 2", "Heading 3"):     # todo el texto en negro
        hs = doc.styles[h]
        hs.font.name = "Times New Roman"
        hs.font.color.rgb = RGBColor(0, 0, 0)
        ppr = hs.element.pPr
        if ppr is not None:     # el estilo Title de la plantilla trae una línea azul inferior
            for bdr in ppr.findall(qn("w:pBdr")):
                ppr.remove(bdr)
        hs.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
        rf = hs.element.rPr.rFonts if hs.element.rPr is not None else None
        if rf is not None:      # la plantilla fija la fuente del tema (Calibri Light); se quita para usar Times
            for a in ("w:asciiTheme", "w:hAnsiTheme", "w:eastAsiaTheme", "w:cstheme"):
                rf.attrib.pop(qn(a), None)

    return doc


# Tablas del texto principal y del material suplementario: clave de la marca → (clave en make_tables, anchos en cm,
# tamaño de letra, horizontal)
_MAIN_TABLES = {"feed": ("table1_feedstock_process", [5.0, 3.6, 1.8, 5.6], 8, False),
                "keypar": ("table2_key_parameters", [5.0, 1.8, 2.0, 6.6, 3.4, 3.4, 1.4, 1.6], 8, True),
                "pareto": ("table3_pareto", [4.3, 1.6, 1.6, 2.2, 1.4, 1.4, 1.4, 3.0, 3.4, 1.8, 1.6], 8, True),
                "mc": ("table4_montecarlo", [4.2, 2.6, 1.7, 1.5, 1.4, 2.0, 2.0], 8, False),
                "routes": ("table6_routes", [3.6, 2.4, 1.8, 2.2, 1.8, 2.2, 1.6, 2.0], 8, False),
                "lcc": ("table_lcc_structure", None, 8, False)}
_SUPP_TABLES = {"params": ("table2_inventory_cost", [4.6, 3.2, 1.9, 7.0, 3.0, 3.2, 1.4, 1.5], 7),
                "eq": ("table_s2_equations", [2.2, 7.6, 6.0, 1.8, 7.1], 7.5),
                "scale": ("table5_scale", None, 8), "steam": ("table7_steam", None, 8),
                "topsis": ("table_topsis_sensitivity", None, 8),
                "validation": ("table5_validation", [5.0, 2.0, 2.0, 2.2, 2.4, 3.4, 1.7, 1.8, 2.0], 8)}
_SUPP_DESC = {"params": "parámetros que no figuran en las Tablas ⟦T:feed⟧ y ⟦T:keypar⟧, con la base de sus datos, su "
                        "rango en el Monte Carlo y su ρ de Spearman", "eq": "ecuaciones del modelo y su origen",
              "scale": "escenarios de escala y de régimen de operación", "steam": "crédito por el vapor exportado",
              "topsis": "sensibilidad del compromiso a la normalización y a los pesos de TOPSIS",
              "validation": "comparación del modelo con el estudio publicado"}
PENDING_DATA = "[DATO PENDIENTE: {}]"


def _supp_layout(R):
    """Bloques del material suplementario en el orden de primera cita de su elemento principal."""
    numbering(R)
    order = {k: i for i, k in enumerate(R["_numbering_order"])}
    return sorted(_supp_blocks(R), key=lambda b: order[b[2][0]])


def _refs_block(doc, refs, size=None):
    """Lista de referencias con sangría francesa y una línea en blanco entre entradas."""
    from docx.shared import Cm
    for i, ref in enumerate(refs):
        if i:
            doc.add_paragraph()
        pr = doc.add_paragraph()
        _runs(pr, ref, size=size)
        pr.paragraph_format.left_indent = Cm(1.0)
        pr.paragraph_format.first_line_indent = Cm(-1.0)


def _main_refs(R):
    """Referencias de la lista del artículo (las calcula build_docx; si aún no se generó el borrador, se genera)."""
    if "_main_refs" not in R:
        build_docx(R)
    return set(R["_main_refs"])


def build_supplementary_docx(R):
    """Material suplementario: notas técnicas y tablas S, numeradas por orden de primera cita."""
    tables = R.get("tables") or make_tables(R)
    doc = _new_document()
    from docx.enum.section import WD_ORIENT
    from docx.shared import Cm, Pt
    sec = doc.sections[0]     # todo el suplementario en horizontal
    sec.orientation, sec.page_width, sec.page_height = WD_ORIENT.LANDSCAPE, Cm(29.7), Cm(21.0)
    mp = numbering(R)
    doc.add_heading("Material suplementario", level=0)
    _runs(doc.add_paragraph(), proposed_title(R) + ".", italic=True)
    for title, ps, keys in _supp_layout(R):
        kind, key = keys[0]
        if kind == "N":
            doc.add_heading(f"Nota S{mp[(kind, key)]}. {title}", level=1)
        elif title:
            doc.add_heading(title, level=1)
        for t in ps:
            _runs(doc.add_paragraph(), _num(R, t))
        for kind, key in keys:
            if kind != "S":
                continue
            tk, widths, pt = _SUPP_TABLES[key]
            t = tables.get(tk)
            if t:
                _add_table(doc, t["title"], t["columns"], t["rows"], widths_cm=widths, font_pt=pt, note=t.get("note"))
    txt = _doc_text(doc)
    main = _main_refs(R)
    refs = [r for r in _reference_list(R, tables, [txt]) if _cited(r, txt)]
    extra = [r for r in refs if r not in main]
    if refs:
        doc.add_heading("Referencias del material suplementario", level=1)
        _runs(doc.add_paragraph(), ("Se listan solo las referencias que no figuran en el artículo; las demás citas de "
                                    "este material están en la lista de referencias del artículo.") if extra else
              "Todas las referencias citadas en este material están en la lista de referencias del artículo.",
              italic=True)
        _refs_block(doc, extra, size=Pt(8))
    buf = io.BytesIO()
    _scrub_doc(doc)
    doc.save(buf)
    return buf.getvalue()


# Longitud de párrafo del borrador: entre PARA_MIN y PARA_MAX palabras en lo posible
PARA_MIN, PARA_MAX = 80, 140
_NO_END = re.compile(r"(?:\bal|\bEc|\bp|\bpp|\bFig|\bart|\bvs|\bU\.S|S\.N\.I|n\.º|\bNo|\bVol|\bed|\b[A-Z])\.$")
def _sentences(text):
    """Divide un párrafo en oraciones: punto seguido de espacio y mayúscula, salvo abreviaturas e iniciales."""
    out, start = [], 0
    for m in re.finditer(r"[.!?](?=\s+[A-ZÁÉÍÓÚÑ¿(«])", text):
        if _NO_END.search(text[max(start, m.start() - 8):m.end()]):
            continue
        out.append(text[start:m.end()].strip())
        start = m.end()
    tail = text[start:].strip()
    return out + ([tail] if tail else [])


def _reflow(ps, lo=PARA_MIN, hi=PARA_MAX):
    """Reparte los párrafos de una sección para que, en lo posible, tengan entre ``lo`` y ``hi`` palabras: une
    párrafos cortos consecutivos si caben juntos y parte los largos por oraciones en trozos parecidos. No toca las
    indicaciones entre corchetes."""
    wc = lambda t: len(t.split())  # noqa: E731
    merged = []
    for t in ps:
        if (merged and not t.startswith("[") and not merged[-1].startswith("[")
                and (wc(merged[-1]) < lo or wc(t) < lo) and wc(merged[-1]) + wc(t) <= hi):
            merged[-1] = merged[-1] + " " + t
        else:
            merged.append(t)
    def split(t):
        """Parte por oraciones en trozos parecidos; vuelve a partir los que aún pasan de ``hi``."""
        n_w, sents = wc(t), _sentences(t)
        if n_w <= hi or len(sents) < 2:
            return [t]
        k = -(-n_w // hi)                      # número de trozos
        target = n_w / k
        parts, cur, acc = [], [], 0
        for snt in sents:
            w = wc(snt)
            if cur and acc + w / 2 > target:
                parts.append(" ".join(cur))
                cur, acc = [], 0
            cur.append(snt)
            acc += w
        if cur:
            if parts and acc < lo / 2 and wc(parts[-1]) + acc <= hi:
                parts[-1] += " " + " ".join(cur)
            else:
                parts.append(" ".join(cur))
        if len(parts) == 1:                    # una oración domina: corte en la mitad de las oraciones
            h = len(sents) // 2
            parts = [" ".join(sents[:h]), " ".join(sents[h:])]
        return [q for x in parts for q in split(x)]

    out = []
    for t in merged:
        out.extend([t] if t.startswith("[") else split(t))
    return out


def _and_list(items):
    items = list(items)
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " y " + items[-1]


def _fig_captions(R):
    """Pie de cada figura (inglés), por clave de la marca ⟦F:·⟧."""
    n_mc, pr, fl = R["mc"]["n"], R["mc"]["paired"], R["comp"]["flows"]
    fu = _fu(R)
    ha = (R.get("routes") or {}).get("heat_alt")
    return {
        "hotspots": ("Stage contributions (hotspots) to the seven TRACI 2.1/2.2 impact categories at the TOPSIS "
                     "compromise, normalized to 100%.", 16.0),
        "pareto": (f"Pareto front of life-cycle cost versus {R['obj2']} per {fu} with the TOPSIS compromise and its "
                   "Monte Carlo 95% parametric uncertainty intervals (2.5th–97.5th percentiles).", 8.5),
        "sankey": (f"Energy (a) and carbon (b) flows of the TOPSIS compromise per {fu}. Band widths are proportional to "
                   "the flow. The loop shows steam recovered for process heat. Grid electricity for pumps, blower and "
                   f"effluent treatment ({n(fl['energy']['electricity_other'])} MJ per {fu}) is not shown. The latent "
                   "heat of drying leaves the system with the dryer exhaust, so the outputs add up to 100% of the "
                   "inputs. Flows below 0.5% of the input are grouped with losses, except the carbon discharged with "
                   "the effluent in panel (b), which is always shown.", 16.0),
        "mc": ((f"Monte Carlo distributions ({n_mc} paired simulations with common random numbers) of LCC (a) and "
                f"{R['obj2']} (b) for the TOPSIS compromise and the reference design at the centre of the decision "
                "ranges. Shaded areas are 95% parametric uncertainty intervals; P is the share of simulations in which "
                "the compromise outperforms the reference.") if pr["available"] else
               (f"Monte Carlo distributions ({n_mc} simulations) of LCC (a) and {R['obj2']} (b) for the TOPSIS "
                "compromise. Shaded areas are 95% parametric uncertainty intervals. The operating point is fixed, so "
                "there is no distinct reference design."), 16.0),
        "tornado": (f"Spearman rank correlation (ρ) of the ten most influential parameters for LCC and {R['obj2']} at "
                    "the compromise.", 16.0),
        "routes": ("HTC + gasification (decision variables of the TOPSIS compromise) versus direct gasification as a "
                   "function of feedstock moisture, at the same dry composition and dry-solids throughput. Dotted "
                   "line: moisture of the case; diamond: crossover"
                   + (f"; dash-dot lines and hollow diamonds: both routes with "
                      f"{'natural-gas' if ha.get('source') == 'natural_gas' else 'electric'} external heat" if ha else "")
                   + ".", 16.0)}


def _software_txt(R):
    """Detalles de software para «Disponibilidad de datos y código»."""
    import platform
    import scipy
    cfg = R["cfg"]
    conv = R["convergence"]["seeds"][1:]
    return (f"El Monte Carlo usa la semilla {R['mc']['seed']}"
            + (f" y la evaluación de la convergencia las semillas {_and_list([str(x) for x in conv])}" if conv else "")
            + f" (semilla principal de NSGA-II: {cfg['optimization']['seed']}). Para que la trayectoria de NSGA-II sea "
            "idéntica entre plataformas, las variables de decisión se cuantizan a una rejilla diádica de 2^30 "
            "divisiones de su rango y los objetivos y la violación de restricciones a una mantisa de 40 bits tras "
            f"cada operador. Versiones: Python {platform.python_version()}, numpy {np.__version__} y scipy "
            f"{scipy.__version__}.")


def build_docx(R):
    """Devuelve los bytes del borrador .docx."""
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.shared import Cm, Pt

    cfg, meta = R["cfg"], R["cfg"]["meta"]
    tables = R.get("tables") or make_tables(R)
    mp = numbering(R)
    doc = _new_document()

    def para(text, italic=False, bold=False, size=None):
        p = doc.add_paragraph()
        _runs(p, _num(R, text), size=size, bold=bold, italic=italic)
        return p

    # ---- portada: título propuesto, autores con superíndices, afiliaciones, ORCID/correo y autor de correspondencia
    authors, affs = title_page_data()
    tp = doc.add_paragraph()
    tp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    tr = tp.add_run(proposed_title(R))
    tr.bold, tr.font.size = True, Pt(14)
    ap = doc.add_paragraph()
    ap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    for i, a in enumerate(authors):
        _runs(ap, a["name"], markup=False)
        sup = ",".join(str(k) for k in a["sup"]) + ("*" if a.get("corresponding") else "")
        rs = ap.add_run(sup)
        rs.font.superscript = True
        if i < len(authors) - 1:
            ap.add_run(", ")
    for k, aff in enumerate(affs, 1):
        pa = doc.add_paragraph()
        pa.alignment = WD_ALIGN_PARAGRAPH.LEFT
        rk = pa.add_run(str(k))
        rk.font.superscript = True
        _runs(pa, " " + aff, markup=False)
    doc.add_paragraph()
    for a in authors:
        pi = doc.add_paragraph()
        pi.alignment = WD_ALIGN_PARAGRAPH.LEFT
        pi.paragraph_format.space_after = Pt(0)
        _runs(pi, f"{a['name']}: {a['orcid']} / {a['email']}", size=Pt(9), markup=False)
    corr = next(a for a in authors if a.get("corresponding"))
    doc.add_paragraph()
    pc = doc.add_paragraph()
    pc.alignment = WD_ALIGN_PARAGRAPH.LEFT
    rc = pc.add_run("* Autor de correspondencia")
    rc.bold = True
    pc.add_run(f"\n{corr.get('full_name', corr['name'])}\n{corr['email']}")
    doc.add_page_break()

    doc.add_heading("Resumen", level=1)
    para(_abstract(R))
    para("Palabras clave: " + "; ".join(keywords(R)) + ".", italic=True)

    doc.add_heading("1. Introducción", level=1)

    pngs = plotting.render_all(R["plot"], dpi=int(meta.get("dpi", 300) or 300), fmt="png")
    caps = _fig_captions(R)
    placed = set()

    def add_fig(key):
        name = plotting.FIGURE_NAMES[key]
        cap, w = caps[key]
        doc.add_picture(io.BytesIO(pngs[name]), width=Cm(w))
        doc.paragraphs[-1].alignment = 1
        pc_ = doc.add_paragraph()
        r1 = pc_.add_run(f"Figure {mp[('F', key)]}. ")
        r1.bold = True
        pc_.add_run(_num(R, cap))

    def place(ps):
        """Coloca, tras una sección, las tablas y figuras que esa sección cita por primera vez."""
        for t in ps:
            for m in _TOKEN.finditer(t):
                k = (m.group(1), m.group(2))
                if k in placed or k[0] not in "TF":
                    continue
                placed.add(k)
                if k[0] == "F":
                    add_fig(k[1])
                    continue
                tk, widths, pt, land = _MAIN_TABLES[k[1]]
                tb = tables[tk]
                _add_table(doc, tb["title"], tb["columns"], tb["rows"], widths_cm=widths, font_pt=pt,
                           note=tb.get("note"), landscape=land)

    doc.add_heading("2. Materiales y Métodos", level=1)
    for h, ps in _methods(R):
        doc.add_heading(h, level=2)
        for t in _reflow(ps):
            para(t)
        place(ps)
    doc.add_heading("3. Resultados", level=1)
    for h, ps in _results(R):
        doc.add_heading(h, level=2)
        for t in _reflow(ps):
            para(t)
        place(ps)
    doc.add_heading("4. Discusión", level=1)
    h, ps = _limitations(R)
    doc.add_heading(h, level=2)
    for t in ps:
        para(t)
    place(ps)
    doc.add_heading("5. Conclusiones", level=1)

    doc.add_heading("Material suplementario", level=1)
    items = []
    for title, _ps, keys in _supp_layout(R):
        kind, key = keys[0]
        if kind == "N":
            items.append(f"Nota S{mp[(kind, key)]}, {title[:1].lower() + title[1:]}")
        for kind, key in keys:
            if kind == "S" and _SUPP_TABLES[key][0] in tables:
                items.append(f"Tabla S{mp[(kind, key)]}, {_SUPP_DESC[key]}")
    para("; ".join(items) + ". Se entrega como archivo aparte.", italic=True)

    doc.add_heading("Disponibilidad de datos y código", level=1)
    para(f"La configuración del análisis, los resultados numéricos, las figuras y el script reproduce_analysis.py, que "
         f"reevalúa el modelo y repite el Monte Carlo y NSGA-II con las mismas semillas, forman el paquete de "
         f"reproducibilidad de este trabajo. CIRCULA v{R['version']} está disponible en "
         f"https://github.com/CarlosSalasMacias/CIRCULA. " + _software_txt(R) + " El paquete de reproducibilidad está "
         f"depositado en " + PENDING_DATA.format("repositorio y DOI del paquete, p. ej. Zenodo") + ".")

    doc.add_heading("Declaración de uso de herramientas automatizadas", level=1)
    para(PENDING_DATA.format(
        f"declaración de uso de herramientas automatizadas; las tablas, las figuras y los apartados de Materiales y "
        f"Métodos y de Resultados de este borrador se generaron con CIRCULA v{R['version']} a partir de la "
        f"configuración y las semillas del paquete de reproducibilidad; indicar quién revisó el contenido y qué "
        f"política de la revista aplica"))

    doc.add_heading("Referencias", level=1)
    refs = [r for r in _reference_list(R, tables) if _cited(r, _doc_text(doc))]
    R["_main_refs"] = refs
    _refs_block(doc, refs)

    buf = io.BytesIO()
    _scrub_doc(doc)
    doc.save(buf)
    return buf.getvalue()


# ---------------------------------------------------------------------------------------------------------
# Registro interno (no publicable): lo que los autores completan o revisan antes de enviar
# ---------------------------------------------------------------------------------------------------------
def _indicative_influential(R, thr=0.2):
    """Parámetros con base «Engineering estimate» y |ρ| ≥ thr con algún objetivo."""
    sens, out = R["sens"], []
    for k in sens.index:
        if k in catalog.PARAMS and catalog.param_origin(k, R["p"].get(k), R["cfg"].get("location"),
                                                        R["cfg"]["feedstock"]["id"])[1] == "indicative":
            hits = [(o, float(sens.loc[k, o])) for o in sens.columns if abs(float(sens.loc[k, o])) >= thr]
            if hits:
                out.append((k, sorted(hits, key=lambda t: -abs(t[1]))))
    return sorted(out, key=lambda kv: -abs(kv[1][0][1]))


def author_pending(R):
    """Pendientes de los autores (markdown) para el registro interno: indicaciones de redacción y datos que completan o revisan los autores."""
    tables = R.get("tables") or make_tables(R)
    intro, disc, concl = _guide(R)
    L = [f"# Pendientes de los autores (CIRCULA v{R['version']})", "",
         "## Resumen", "",
         f"- Añadir al inicio 1-2 oraciones sobre {_res(R)}{_place(R)}: cuánto se genera y qué problema causa su "
         "manejo actual (datos oficiales del lugar).",
         "- Cerrar el resumen con la implicación práctica.", "",
         "## Título", "",
         f"- Título propuesto: «{proposed_title(R)}». "
         + ("Habla de «treatment» porque el vapor exportado no se acredita; si hay un usuario del vapor, activar el "
            "crédito o cambiar el título." if not R["p"].get("steam_credit") else "Revisar."), "",
         "## 1. Introducción (esquema CARS de Swales)", ""]
    for h, ps in intro:
        L += [f"### {h}", ""] + [f"- {t}" for t in ps] + [""]
    L += ["## 4. Discusión", "",
          "El borrador trae generado el apartado de limitaciones; los demás apartados los redactan los autores.", ""]
    for h, ps in disc:
        L += [f"### {re.sub(r'^[0-9.]+ ', '', h)}", ""] + [f"- {t}" for t in ps] + [""]
    L += ["## 5. Conclusiones", ""] + [f"- {t}" for _, ps in concl for t in ps] + [""]
    unv = _indicative_influential(R)
    if unv:
        L += ["## Datos que conviene medir o verificar primero", "",
              "Parámetros con base «Engineering estimate» y |ρ| ≥ 0.2 con algún objetivo:", ""]
        for k, h in unv:
            L.append(f"- {catalog.PARAMS[k]['label']} ({k}): " + "; ".join(f"ρ = {n(r, 3)} con {o}" for o, r in h))
        L.append("")
    rt = R.get("routes")
    if rt:
        eg = _ecotox_grid_txt(R, rt["moisture"], rt["keys"])
        if eg:
            L += ["## Comparación entre rutas", "", "- " + eg.lstrip(". ") + ".", ""]
    refs = [r for r in _reference_list(R, tables) if "DATO PENDIENTE" in r or not re.search(r"https?://|doi", r)]
    if refs:
        L += ["## Referencias por completar (sin DOI, URL o datos de publicación)", ""] + [f"- {r}" for r in refs] + [""]
    L += ["## Campos [DATO PENDIENTE: …] del borrador", "",
          "- Portada: autores 1 a n, afiliaciones, ORCID y correos.",
          "- Disponibilidad de datos y código: repositorio y DOI del paquete.",
          "- Declaración de uso de herramientas automatizadas.", ""]
    return "\n".join(L)


def source_registry_rows(R):
    """Verificación de fuentes del registro interno: cada fila de las tablas con su fuente corta, su base y la fuente completa."""
    tables = R.get("tables") or make_tables(R)
    rows = []
    for tk in ("table1_feedstock_process", "table2_key_parameters", "table2_inventory_cost"):
        t = tables.get(tk)
        if not t:
            continue
        full = t.get("sources_full") or []
        cols = t["columns"]
        i_src = cols.index("Source")
        i_bas = cols.index("Data basis") if "Data basis" in cols else None
        for r, f in zip(t["rows"], full):
            rows.append([tk, r[0], r[1], r[2], r[i_src], r[i_bas] if i_bas is not None else "", f])
    for k, pr in catalog.PARAMS.items():
        src, st = catalog.param_origin(k, R["p"].get(k) if not isinstance(R["p"].get(k), bool) else None,
                                       R["cfg"].get("location"), R["cfg"]["feedstock"]["id"])
        rows.append(["catalog", k, R["p"].get(k), pr["unit"], _source_cell(catalog.source_en(src)), st, src])
    return rows
