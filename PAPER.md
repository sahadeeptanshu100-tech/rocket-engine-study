# When does the wall metal matter in a rocket engine?

Deeptanshu · Dec 24, 2026

## Abstract

Liquid rocket engines keep their walls solid by running cold fuel through channels in the metal. New wall alloys are often promoted for the performance they unlock. This study asks how much payload the metal really buys once the cooling is redesigned to suit it.

A purpose-written simulator searched for the best 100 kN engine for four fuels and six wall metals, about six million engine evaluations in all. It reproduces a NASA combustion example within 0.2% and seven NASA wall temperatures it was not tuned on within 13%.

- **Single-use engines:** the best and worst of five copper alloys differ by only 8 to 13 kg of payload with hydrogen, kerosene and ethanol, and by 76 kg with methane, out of 4,000 to 6,000 kg.
- **Better conductivity:** doubling it adds 1 to 21 kg.
- **Reusable engines:** when repeated firings must not stretch the wall, soft copper loses 50 to 304 kg, and strength decides the ranking.
- **Kerosene:** letting the fuel run 20% hotter before it cokes is worth about 230 kg, far more than any copper alloy.

The metal matters when it sets the limit that stops the design. These are simulated results from a simplified model. Nothing was built or fired.

## Introduction

The gas in a rocket engine is hotter than 3,000 K, and copper melts at 1,358 K. Regenerative cooling closes that gap: fuel flows through hundreds of small channels in the wall before it burns. The wall metal must conduct heat well, stay strong when hot and survive repeated firing.

Earlier work covers the parts of this problem.

- **Channels.** Carlile and Quentmeyer (1992) and Wadel (1997, 1998) showed that deep, narrow channels lower the wall temperature of hydrogen engines. Pizzarelli et al. (2014) searched for the best channel shape at a fixed pressure drop.
- **Metals.** Ellis et al. (2000), de Groh et al. (2008) and Chen et al. (2023) measured copper alloys. Gradl et al. (2019) hot-fired printed chambers made from chromium–niobium copper alloys.
- **Heat load.** Pizzarelli (2021) collected 488 heat-transfer measurements. Fagherazzi et al. (2023) calibrated a simple thermal model against experiments.
- **Fuels.** Burkhardt et al. (2004) and Preclik et al. (2005) compared kerosene and methane for reusable boosters.

A common argument links a better metal directly to a better engine. Bhat and Greene (2015), for example, propose copper–diamond walls because higher conductivity could raise performance significantly. Testing that needs two things together: a fresh cooling design for each metal, and a payload at the end. The search for this paper found no study that does both across several fuels. It covered a few databases only, so related work may exist.

The question is: **once the cooling is redesigned for each metal, how much payload does the metal decide, and when?**

## Method

### The engine and its job

Every engine gives 100 kN of thrust in vacuum, has a nozzle exit 1.0 m wide and drives its pumps with a small gas generator. It pushes a 20 t stage that must gain 4,500 m/s. Payload is what remains after propellant, tanks and 900 kg of fixed hardware:

$$
m_{payload} = m_0\,e^{-\Delta v / v_e} - m_{tanks} - m_{dry}
$$

Payload therefore counts every benefit and cost at once. A higher chamber pressure gives a better nozzle, but it heats the wall more and takes more pump power.

### The simulator

1. **Gas.** Chemical equilibrium gives the flame temperature, exhaust speed and gas properties, using NASA thermodynamic data in Cantera.
2. **Heat to the wall.** The Bartz (1957) equation sets the heat flow at 41 positions along the chamber and nozzle:

$$
h_g = \frac{0.026}{D_t^{0.2}}\left(\frac{\mu^{0.2} c_p}{Pr^{0.6}}\right)\left(\frac{p_c}{c^*}\right)^{0.8}\left(\frac{A_t}{A}\right)^{0.9}\sigma
$$

3. **Fuel-rich layer.** The outer 19% of the flow can run richer in fuel, which cools the gas near the wall and costs some performance.
4. **Wall and channels.** Heat crosses the wall, spreads into the ribs and enters the fuel. Fuel properties come from CoolProp (Bell et al., 2014). Channel friction follows Haaland (1983), and bends are included.
5. **Pumps.** Pump power includes the pressure lost in the channels and the extra fuel that feeds the turbine.

### Limits

| Limit | Value |
| --- | --- |
| Metal, gas side | 667 K soft copper; 773 K Cu-Cr-Zr and Cu-Ag-Zr; 973 K both niobium alloys; 1,000 K nickel superalloy |
| Metal, fuel side | 590 K kerosene and ethanol, 970 K methane, to avoid fuel deposits |
| Channel wall stress | Two thirds of yield strength |
| Channel and rib width | At least 0.5 mm |
| Wall thickness | 0.6 to 1.5 mm |
| Reusable engines only | Thermal stress low enough that heating cycles do not yield the wall each time |

The reuse limit compares the thermal stress across the hot wall with twice the yield strength, the point where repeated yielding starts:

$$
\frac{E\,\alpha\,\Delta T}{2(1-\nu)} \le 2\,\sigma_y
$$

### Metals and fuels

The metals are soft pure copper, Cu-Cr-Zr (UNS C18150), Cu-Ag-Zr (3% silver and 0.5% zirconium by weight), Cu-8Cr-4Nb and Cu-4Cr-2Nb (atomic percent), and an aged nickel superalloy (UNS N07718). Their conductivity and strength vary with temperature and come from the sources above, with handbook values where those had gaps. The fuels are hydrogen, methane, kerosene and ethanol, all burned with liquid oxygen.

### The search

Differential evolution (Storn and Price, 1997) chose nine values for each engine: chamber pressure, mixture, the fuel-rich layer, and six wall and channel sizes. The study ran 384 searches. The main, reuse, heat and metal-property tests were each searched twice from different starting points. The two answers for the copper engines in the main test agreed within 4 kg.

## Checks against published data

| Check | Published | Model | Tuning | Source |
| --- | --- | --- | --- | --- |
| Flame temperature, hydrogen | 3,384 K | 3,388 K | None | McBride and Gordon (1996) |
| Throat heat flow, 11 kerosene firings | 32–115 MW/m² | measured is 0.97 × model on average, spread 0.12 | None; values read from a plot | Masters et al. (1988) |
| Heat flow left with a fuel-rich layer | 53% | 54% | None | Masters et al. (1988) |
| Combustion efficiency left with that layer | 95.5% | 95.7% | None | Masters et al. (1988) |
| Hydrogen chamber wall, seven cases | 609–685 K | −5% to +13% | One factor, on an eighth case | Wadel (1997, 1998); Wadel and Meyer (1996) |
| Hydrogen chamber pressure drop, three cases | 3.7–4.8 MPa | +8% to +13% | None | Wadel (1997) |

The hydrogen wall temperatures are NASA’s own calculated values, not direct measurements. The coolant heat-transfer factor for hydrogen, 1.53, was tuned on one design.

![Model and published values for kerosene heat flow and hydrogen wall temperature](figures/fig1_validation.png)

*Figure 1. The model against published values. Left: measured heat flow in kerosene engines. Right: NASA’s calculated wall temperatures for a hydrogen chamber.*

## Results

### With a redesign, most copper alloys come out level

| Payload, kg | Hydrogen | Methane | Kerosene | Ethanol |
| --- | --- | --- | --- | --- |
| Cu-4Cr-2Nb | 5,954 | 4,605 | 4,075 | 4,077 |
| Cu-8Cr-4Nb | 5,954 | 4,601 | 4,072 | 4,076 |
| Cu-Cr-Zr | 5,951 | 4,560 | 4,073 | 4,073 |
| Cu-Ag-Zr | 5,950 | 4,557 | 4,071 | 4,072 |
| Soft copper | 5,946 | 4,528 | 4,066 | 4,064 |
| Nickel superalloy | 5,605 | 4,099 | 3,967 | 3,769 |

Differences under about 4 kg are within the search’s own scatter. Fuel choice moves payload by up to 1,890 kg, and the five copper alloys by 8 to 76 kg. Nickel superalloy conducts heat poorly and loses 108 to 506 kg.

Swapping metals without a redesign gives a different picture. Putting soft copper into the hydrogen engine designed for Cu-Cr-Zr, and lowering only the pressure to make it safe, costs 166 kg. Redesigning the channels as well cuts that loss to 8 kg. **A plain swap overstated the cost of soft copper by 1.2 times for methane and 20 times for hydrogen.**

![Payload loss for each copper alloy after a plain swap and after a full redesign](figures/fig2_swap_or_redesign.png)

*Figure 2. Payload lost by each copper alloy after a plain swap and after a full redesign.*

### What stops each engine

The reason is which limit is reached first.

- **Hydrogen** engines do reach the metal limit, but payload is almost flat with pressure there. Near 21 MPa, pump power eats the gain, so moving the limit buys little.
- **Methane** engines are stopped by metal temperature, so an alloy that runs hotter helps. This is the only fuel where the copper alloy clearly matters.
- **Kerosene and ethanol** engines are stopped on the fuel side. The metal could run hotter, but the fuel would leave deposits.

![Temperature of the metal and fuel along the best engine for each fuel](figures/fig3_wall_temperatures.png)

*Figure 3. Temperatures along the best Cu-4Cr-2Nb engine for each fuel.*

### What a better metal would be worth

Changing one property of Cu-4Cr-2Nb at a time shows what alloy development could buy for a single-use engine.

- Doubling conductivity adds 1 kg with hydrogen, 12 kg with methane, 16 kg with ethanol and 21 kg with kerosene.
- Raising the temperature limit by 200 K adds 10 kg with methane and under 3 kg with the others.
- Halving or raising strength changes payload by 1 kg or less.

Losses are steeper than gains. For methane, halving conductivity costs 45 kg, and lowering the limit by 200 K costs 49 kg.

![Payload change when conductivity, temperature limit or strength changes](figures/fig4_property_value.png)

*Figure 4. The payload value of better or worse metal properties.*

### Reuse changes the answer

When repeated heating must not yield the wall, soft copper falls 304 kg behind with hydrogen, 290 kg with methane, 161 kg with ethanol and 50 kg with kerosene. Its engines have to drop to 3.4–7.8 MPa. Strength, worth almost nothing in a single-use engine, now sets the order. With hydrogen, Cu-Cr-Zr loses 3 kg, Cu-4Cr-2Nb 31 kg and Cu-Ag-Zr 77 kg.

That ranking depends on how the chamber is made. De Groh et al. (2008) found that a 935 °C brazing cycle weakens Cu-Cr-Zr. At half strength it loses 32 kg with hydrogen, level with full-strength Cu-4Cr-2Nb.

![Payload of single-use and reusable engines for each copper alloy](figures/fig5_reuse.png)

*Figure 5. Payload when the engine must be reusable.*

### Fuel, mixture and channels

- **Fuel-rich layer.** It is essential for kerosene: without it, payload falls by 313 kg. The searches barely used it for the other fuels in copper engines.
- **Coking limit.** Raising kerosene’s limit by 20%, from 590 to 708 K, adds 215 to 230 kg with the stronger copper alloys. Lowering it by 10% costs about 60 kg.
- **Mixture.** The best mixture supplies 87% of the oxygen for complete burning with hydrogen, 94% with methane, 75% with kerosene and 99% with ethanol.
- **Channel depth.** Limiting height to twice the width costs 4 to 20 kg.
- **Roughness.** Rough channels of 20 µm, typical of a printed part, change payload by 0 to +26 kg. The extra mixing makes up for the extra friction once the channels are resized.

![Payload change for six design changes](figures/fig6_levers.png)

*Figure 6. What each design change does to payload.*

![Payload change with mixture for each fuel](figures/fig7_mixture.png)

*Figure 7. Payload against mixture. The kerosene line falls sharply once the wall can no longer be protected.*

### Does the result survive uncertainty?

Heat flow in rocket engines is hard to predict. All engines were redesigned for 25% less and 30% more heat. Cu-4Cr-2Nb stayed best or level in all eight cases. With 30% more heat the spread between copper alloys grew to 22 kg for hydrogen, 76 kg for ethanol and 215 kg for methane, and it stayed at 9 kg for kerosene.

Designing for that extra heat from the start costs Cu-4Cr-2Nb engines 4 to 46 kg. It is worth paying. When 1,500 random errors were applied to each finished engine, only 30% to 48% of the runs stayed within every limit. The errors in heat flow moved the wall by far more than those in conductivity: one standard deviation was worth 50 to 144 K, against 7 to 19 K.

## Discussion

### What an engineer can use

1. **Find the limit first.** If the fuel cokes or the pumps stop paying, a better alloy buys almost nothing.
2. **Redesign before you compare metals.** A plain swap mostly measures how well the old channels suit the new metal.
3. **For single-use copper engines, choose on cost, supply and ease of making,** unless the fuel is methane.
4. **For reusable engines, compare strength after manufacture,** including any brazing.
5. **Measure heat flow.** It is the largest uncertainty here, and designing without a margin fails more often than not.

This also bounds the case for very conductive walls. In this problem even a perfect doubling is worth at most 21 kg of payload. It could still pay through longer life, which this study does not price.

### Limits

- The model is one-dimensional. It has no combustion instability, injector streaks or start-up transients.
- The heat equations carry errors of 10% to 20% or more, and the hydrogen factor was tuned on one NASA design.
- Coking limits, turbine values and some metal properties are typical figures. Several values were read by eye from published plots. The 590 K limit for ethanol is an assumption.
- The reuse limit is strict. Real engines accept some yielding and a finite life. Creep and chemical attack are left out.
- Hydrogen’s best pressure of about 21 MPa is a model result for this engine cycle, and it is higher than most such engines run.
- The hardware mass is fixed. Swapping metals would change the wall’s mass by well under 1 kg at this size.
- Results apply to one thrust, one nozzle width and one mission.

### Conclusion

For a single-use engine with copper walls, the fuel and the cooling design decide the payload, and the choice of copper alloy barely shows unless the fuel is methane. For a reusable engine the metal matters again, through its strength. The useful question for an alloy is which limit it moves, and whether that limit is the one stopping the engine.

## Data and disclosure

The code, results and figures are in the project’s GitHub repository, rocket-engine-study. An AI assistant (Claude) wrote the code, ran the simulations and drafted this paper for Deeptanshu’s project. The paper has not been peer reviewed. It is a study of trends and not a design for an engine.

## References

Items marked † were used from their abstract or record only.

1. Bartz, D. R. (1957). A simple equation for rapid estimation of rocket nozzle convective heat transfer coefficients. *Jet Propulsion*, 27(1), 49–51. †
2. Bell, I. H., Wronski, J., Quoilin, S. and Lemort, V. (2014). Pure and pseudo-pure fluid thermophysical property evaluation and the open-source thermophysical property library CoolProp. *Industrial & Engineering Chemistry Research*, 53, 2498–2508. [doi:10.1021/ie4033999](https://doi.org/10.1021/ie4033999) †
3. Bhat, B. N. and Greene, S. E. (2015). High thermal conductivity NARloy-Z-diamond composite liner for advanced rocket engines. [SciSpace record](https://scispace.com/papers/high-thermal-conductivity-narloy-z-diamond-composite-liner-2cny9m3nk2) †
4. Burkhardt, H., Sippel, M., Herbertz, A. and Klevanski, J. (2004). Kerosene vs. methane: a propellant tradeoff for reusable liquid booster stages. *Journal of Spacecraft and Rockets*, 41, 762–769. [doi:10.2514/1.2672](https://doi.org/10.2514/1.2672) †
5. Carlile, J. A. and Quentmeyer, R. J. (1992). An experimental investigation of high-aspect-ratio cooling passages. [NASA 19920016715](https://ntrs.nasa.gov/citations/19920016715) †
6. Chen, X. et al. (2023). Thermophysical properties of additively manufactured (AM) GRCop-42 and GRCop-84. *Materials Today Communications*, 36, 106665. [doi:10.1016/j.mtcomm.2023.106665](https://doi.org/10.1016/j.mtcomm.2023.106665)
7. de Groh, H. C., Ellis, D. L. and Loewenthal, W. S. (2008). Comparison of GRCop-84 to other Cu alloys with high thermal conductivities. *Journal of Materials Engineering and Performance*, 17, 594–606. [doi:10.1007/s11665-007-9175-3](https://doi.org/10.1007/s11665-007-9175-3)
8. Ellis, D. L., Keller, D. J. and Nathal, M. V. (2000). Thermophysical properties of GRCop-84. [NASA 20000064095](https://ntrs.nasa.gov/citations/20000064095)
9. Fagherazzi, M., Santi, M., Barato, F. et al. (2023). A simplified thermal analysis model for regeneratively cooled rocket engine thrust chambers and its calibration with experimental data. *Aerospace*, 10(5), 403. [doi:10.3390/aerospace10050403](https://doi.org/10.3390/aerospace10050403)
10. Gradl, P. R., Protz, C. S., Cooper, K. et al. (2019). GRCop-42 development and hot-fire testing using additive manufacturing powder bed fusion for channel-cooled combustion chambers. [doi:10.2514/6.2019-4228](https://doi.org/10.2514/6.2019-4228)
11. Haaland, S. E. (1983). Simple and explicit formulas for the friction factor in turbulent pipe flow. *Journal of Fluids Engineering*, 105, 89–90. [doi:10.1115/1.3240948](https://doi.org/10.1115/1.3240948) †
12. Masters, P. A., Armstrong, E. S. and Price, H. G. (1988). High-pressure calorimeter chamber tests for liquid oxygen/kerosene rocket combustion. [NASA 19890006608](https://ntrs.nasa.gov/citations/19890006608)
13. McBride, B. J. and Gordon, S. (1996). *Computer program for calculation of complex chemical equilibrium compositions and applications: II. Users manual and program description*. NASA RP-1311.
14. Pizzarelli, M. (2021). Overview and analysis of the experimentally measured throat heat transfer in liquid rocket engine thrust chambers. *Acta Astronautica*, 184, 46–58. [doi:10.1016/j.actaastro.2021.03.028](https://doi.org/10.1016/j.actaastro.2021.03.028) †
15. Pizzarelli, M., Nasuti, F. and Onofri, M. (2014). Effect of cooling channel aspect ratio on rocket thermal behavior. *Journal of Thermophysics and Heat Transfer*. [doi:10.2514/1.T4299](https://doi.org/10.2514/1.T4299) †
16. Preclik, D., Hagemann, G., Knab, O. et al. (2005). LOX/hydrocarbon propellant trade considerations for future reusable liquid booster engines. [doi:10.2514/6.2005-3567](https://doi.org/10.2514/6.2005-3567) †
17. Storn, R. and Price, K. (1997). Differential evolution: a simple and efficient heuristic for global optimization over continuous spaces. *Journal of Global Optimization*, 11, 341–359. [doi:10.1023/A:1008202821328](https://doi.org/10.1023/A:1008202821328) †
18. Wadel, M. F. (1997). Comparison of high aspect ratio cooling channel designs for a rocket combustion chamber. [doi:10.2514/6.1997-2913](https://doi.org/10.2514/6.1997-2913)
19. Wadel, M. F. (1998). Comparison of high aspect ratio cooling channel designs for a rocket combustion chamber with development of an optimized design. [NASA 19980017619](https://ntrs.nasa.gov/citations/19980017619)
20. Wadel, M. F. and Meyer, M. L. (1996). Validation of high aspect ratio cooling in a 89 kN (20,000 lbf) thrust combustion chamber. [NASA 19960035853](https://ntrs.nasa.gov/citations/19960035853)
