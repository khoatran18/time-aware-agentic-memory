# Kiểm judge GLM-5.3 với đọc tay 100 câu (50 P10 + 50 agent, `valid` và `test_clean`)

**Mục đích:** xem GLM (Surplus) chấm có khớp với người đọc không. **Mẫu:** câu 1–50: P10, ngẫu nhiên (seed 2026), 25 `valid` + 25 `test_clean`. Câu 51–100: agent A1–A5 (mỗi hệ 10 câu, 5 `valid` + 5 `test_clean`), chọn phân tầng theo nhãn GLM (mỗi 5 câu: 2 sai/một phần, 1 từ chối, 1 nhãn lạ hoặc gold nhiều đáp án, còn lại đúng), phủ đủ 8 domain và 31 loại quan hệ. **Người đọc: Claude**, chưa xem nhãn GLM khi chấm, theo luật `judge_m1`. Cột "Người" để bạn kiểm lại và điền; chưa điền. Nhãn của Claude **không sửa sau khi xem nhãn GLM**.

- **Passage đầy đủ:** `blind.md` (câu 1–50) và `blind_agent.md` (câu 51–100), mục `## <số>` khớp cột `#`; passage đúng như GLM nhận (agent: trích từ công cụ).
- **Dữ liệu:** `full.json`, `full_agent.json` (mẫu), `glm_labels*.json`, `claude_labels*.json`; script `local/scripts/make_human_check.py`, `make_human_check_agent.py`.

## Kết quả

| | P10 (50) | Agent (50) | Gộp (100) | Wilson 95% (gộp) |
|---|---|---|---|---|
| `matches_gold` (strict) khớp | 50 | 50 | **100/100** | 96–100% |
| `verdict` khớp | 48 | 41 | **89/100** | 81–94% |
| `refusal_quality` khớp (20 câu từ chối) | 10/10 | 6/10 | 16/20 | – |

- **Strict khớp 100%**: GLM và người đọc cùng quyết định đáp án có khớp gold hay không ở mọi câu.
- **11 câu lệch `verdict`** (2 ở P10, 9 ở agent). Hầu hết là câu mơ hồ về thời điểm hoặc nhãn lỗi: "after X" (#66, #86, #96), cửa sổ thời gian chứa hai đáp án (#70), cả gold và đáp án cùng không cưới/xảy ra đúng lúc (#81), gold không phải đáp án (#69), danh sách mơ hồ theo tháng (#51), và gold nhiều đáp án (#34, #47, GLM sai theo luật 9). Trong 9 câu agent, Claude lỏng hơn GLM ở 5 câu (#66, #70, #81, #86, #96, Claude chấm đúng còn GLM chấm sai) và GLM lỏng hơn Claude ở 2 câu (#51, #69). Câu #68 là Claude không nhất quán với luật 6, GLM đúng theo luật. Câu #93 hai bên khác nhau giữa `partial` và `wrong`.
- **`refusal_quality`** là trường chủ quan nhất (6/10 ở agent): lệch chủ yếu giữa `justified` và `borderline`, không đổi verdict.
- **Phạm vi phủ:** P10 ngẫu nhiên (đại diện phân phối thật); agent phân tầng nên nhiều câu khó hơn thật (19 câu GLM chấm sai trong 50 câu agent, so với 9 câu sai hoặc một phần trong 50 câu P10); do đó tỷ lệ khớp ở nhóm agent là **cận dưới** cho câu khó, không phải tỷ lệ chung của agent.
- **Giới hạn:** người đọc là mô hình ngôn ngữ, không phải người; chưa có hai người đọc độc lập; mỗi agent chỉ 10 câu nên không so từng agent.

## Từng câu

| # | Hệ | Tập | Câu hỏi | Gold | Đáp án hệ | GLM (verdict / strict) | Claude (verdict / strict) | Khớp | Người | Ghi chú |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | P10 | valid | Who hosted the Italian game show, Affari tuoi, between Jun 2005 and Ju… | Pupo | (từ chối) | refusal / sai | refusal / sai | có | |  |
| 2 | P10 | test_clean | Film director Lotte Reiniger resided in which location in early 1940s? | Rome | Rome | correct / đúng | correct / đúng | có | |  |
| 3 | P10 | valid | Who was the female politician who would eventually become mayor of a c… | Barbara Ludwig | Barbara Ludwig | correct / đúng | correct / đúng | có | |  |
| 4 | P10 | valid | The architect Ayuso called which country home in Feb 1989? | Venezuela | Venezuela | correct / đúng | correct / đúng | có | |  |
| 5 | P10 | test_clean | In the period of time in Jan 2001, the Bank of American Plaza in Atlan… | Cousins Properties | (từ chối) | refusal / sai | refusal / sai | có | |  |
| 6 | P10 | test_clean | Love (Indianapolis) was exhibited where between Jul 1970 and Sep 1970? | Indianapolis Museum of Art | Indianapolis Museum of Art | correct / đúng | correct / đúng | có | |  |
| 7 | P10 | test_clean | Which name was officially given to the U.S. Navy's VP-29 between Mar 1… | Patrol Bombing Squadron 122 | Patrol Bombing Squadron 122 (VPB-122) | correct / đúng | correct / đúng | có | |  |
| 8 | P10 | valid | YC had which man as its top person between Jun 2017 and Jan 2018? | Sam Altman | Sam Altman | correct / đúng | correct / đúng | có | |  |
| 9 | P10 | valid | Who was the presenter on Danish TV show Lykkehjulet in early 1990s? | Bengt Burg | Bengt Burg | correct / đúng | correct / đúng | có | |  |
| 10 | P10 | valid | Which team was mangaed by Mazzarri between Oct 2013 and May 2014? | Inter | Inter | correct / đúng | correct / đúng | có | |  |
| 11 | P10 | valid | What Club side fired Davide Pellegrini and replaced him with Italian p… | Hellas Verona | Hellas Verona | correct / đúng | correct / đúng | có | |  |
| 12 | P10 | test_clean | between Jan 1962 and Jul 1962, where did wilson attend school? | Harvard Business School | (từ chối) | refusal / sai | refusal / sai | có | | passage nêu HBS 1961–1963 nên từ chối là không đúng |
| 13 | P10 | valid | In the stretch of time between Apr 1967 and Oct 1967, what job did Lis… | military commander of the Eastern Milita… | (từ chối) | refusal / sai | refusal / sai | có | |  |
| 14 | P10 | test_clean | Who was the Mayor of Kafjord after Dec 2019? | Bernt Eirik Isaksen Lyngstad | Bernt Eirik Isaksen Lyngstad | correct / đúng | correct / đúng | có | |  |
| 15 | P10 | valid | Where was the artist William Keith based at while working in Nov 1864? | San Francisco | San Francisco | correct / đúng | correct / đúng | có | |  |
| 16 | P10 | valid | Which association or organisation did Japanese idol Nana Okada join in… | Tentoumu Chu ! | AKB48 | wrong / sai | wrong / sai | có | | vào AKB48 năm 2012, 2013 mới có sub-unit |
| 17 | P10 | valid | Which German writer was the leader of the city of Saxony in Eastern Ge… | Dieter Noll | (từ chối) | refusal / sai | refusal / sai | có | |  |
| 18 | P10 | test_clean | What was Reinhard Scheer's title between Apr 1906 and Jul 1906? | Kapitän zur See | Kapitän zur See | correct / đúng | correct / đúng | có | |  |
| 19 | P10 | valid | Who was the woman to whom the future German chancellor Gerhard Schröde… | Anne Taschenmacher | Anne Taschenmacher | correct / đúng | correct / đúng | có | |  |
| 20 | P10 | test_clean | The staff of the Chief of the Swedish Air Force known as the Air Staff… | Axel Ljungdahl | Axel Ljungdahl | correct / đúng | correct / đúng | có | |  |
| 21 | P10 | test_clean | English footballer Steve Sidwell was part of what team between Dec 200… | Chelsea | Chelsea | correct / đúng | correct / đúng | có | |  |
| 22 | P10 | valid | Which Serie D club side signed the Italian professional football manag… | Sansovino | Sansovino | correct / đúng | correct / đúng | có | |  |
| 23 | P10 | test_clean | Who led the Lega Nord Piemont political party in late 2000s? | Mario Borghezio | Bernardino Bosio | wrong / sai | wrong / sai | có | |  |
| 24 | P10 | test_clean | What had control of the operation of All Nippon Airways between May 20… | Boeing 787-10s | AirAsia Japan | wrong / sai | wrong / sai | có | | gold không phải đáp án; câu trả lời đảo chiều |
| 25 | P10 | valid | What is the name of the old town studio in Tallinn where Liina Tennosa… | the Vanalinnastuudio | Vanalinnastuudio | correct / đúng | correct / đúng | có | |  |
| 26 | P10 | valid | Scotland's Alex McLeish had the job of coach for what team between Sep… | Motherwell | Motherwell | correct / đúng | correct / đúng | có | |  |
| 27 | P10 | valid | Who was in charge of the SNP between Sep 2003 and Nov 2003? | John Swinney | Alasdair Allan | wrong / sai | wrong / sai | có | | đáp án khác gold, danh sách mơ hồ |
| 28 | P10 | valid | What was named as Dixie state university formally after Nov 2013? | Dixie State University | Dixie State University | correct / đúng | correct / đúng | có | |  |
| 29 | P10 | valid | What radio station hosted The Clitheroe Kid in Jul 1957? | BBC Home Service | BBC Home Service | correct / đúng | correct / đúng | có | |  |
| 30 | P10 | test_clean | What was controlling the No. 73 Squadron RAF in Dec 1955? | de Havilland Vampire FB.9、Venom / 9、Veno… | (từ chối) | refusal / sai | refusal / sai | có | |  |
| 31 | P10 | valid | What football team did Sherif Ashraf play for between Oct 2010 and Nov… | El Gouna FC | El Gouna FC | correct / đúng | correct / đúng | có | |  |
| 32 | P10 | test_clean | Who hosted the talk show The Cycle in Nov 2012? | Krystal Ball / Steve Kornacki / S . E . … | Krystal Ball | correct / đúng | correct / đúng | có | |  |
| 33 | P10 | test_clean | What military rank did Nikolai Kuznetsov (admiral) have after Jun 1953… | Admiral of the Fleet | Admiral of the Fleet | correct / đúng | correct / đúng | có | |  |
| 34 | P10 | test_clean | The Sydney Trains C set had which depot or depots controlling it in la… | Mortdale Maintenance Depot / Hornsby Mai… | Mortdale Maintenance Depot | partial / đúng | correct / đúng | **không** | | gold có 3 depot, trả 1: đúng theo luật 9 (GLM chấm partial) |
| 35 | P10 | valid | Who was football team Atletico Madrid's coach in Jan 2011? | Quique | Quique | correct / đúng | correct / đúng | có | |  |
| 36 | P10 | test_clean | Who led the Lega Nord Piemont political party before Oct 1996? | Domenico Comino | Gipo Farassino | correct / sai | correct / sai | có | | hợp lệ nhưng khác gold |
| 37 | P10 | test_clean | The French politician Pompidou held what role in Apr 1967? | Prime Minister | Prime Minister | correct / đúng | correct / đúng | có | |  |
| 38 | P10 | test_clean | Who was the head officer of the Swedish Lapland Ranger Regiment in Sep… | Håkan Hedström | Björn Lundquist | wrong / sai | wrong / sai | có | | tháng 9/1997 mơ hồ giữa hai chỉ huy |
| 39 | P10 | valid | To whom was Gibbons married to in Apr 2012? | Steven Fenton | Steven Fenton | correct / đúng | correct / đúng | có | |  |
| 40 | P10 | test_clean | Gerard Bilders had a job in what place in Sep 1857? | Oosterbeek | The Hague | wrong / sai | wrong / sai | có | | passage mâu thuẫn |
| 41 | P10 | test_clean | Where did English haematologist Lucy Wills study at between Mar 1917 a… | the London ( Royal Free Hospital ) Schoo… | (từ chối) | refusal / sai | refusal / sai | có | | passage không nêu thời điểm |
| 42 | P10 | test_clean | Who used to be the head educate of the crew Inter Milan between Feb 19… | Johan Cruyffs | (từ chối) | refusal / sai | refusal / sai | có | |  |
| 43 | P10 | valid | The IMU was chaired by which person in Jun 1964? | Georges de Rham | Georges de Rham | correct / đúng | correct / đúng | có | |  |
| 44 | P10 | valid | Which association or organisation had Japanese idol Nana Okada join it… | AKB48 | AKB48 | correct / đúng | correct / đúng | có | |  |
| 45 | P10 | valid | The Federation of the Greens had what chair between Sep 1995 and Dec 1… | Franco Corleone | Carlo Ripa di Meana | wrong / sai | wrong / sai | có | | Ripa di Meana là spokesperson, gold là President of Federal Council |
| 46 | P10 | test_clean | The town of Sarta was located in what country in early 1910s? | Palestine | (từ chối) | refusal / sai | refusal / sai | có | | passage không nêu năm 1910 |
| 47 | P10 | test_clean | What routes were run by the Swiss train network between Mar 1962 and M… | Edelweiss / LOiseau Bleu | TEE 30 Edelweiss — Zürich HB – Basel SBB… | partial / đúng | correct / đúng | **không** | | gold có 2 tuyến, trả 1: đúng theo luật 9 (GLM chấm partial) |
| 48 | P10 | test_clean | The 7th Count de Salis-Soglio, Sir John Francis Charles, resided in wh… | Cairo | (từ chối) | refusal / sai | refusal / sai | có | |  |
| 49 | P10 | test_clean | What team was coached by the English Football Manager Gary Mills in De… | Tamworth | Tamworth | correct / đúng | correct / đúng | có | |  |
| 50 | P10 | valid | which position did Teodor Atanasiu take in Feb 2005? | Minister of National Defence | Defence Minister | correct / đúng | correct / đúng | có | |  |
| 51 | A4 | test_clean | Which person was the coach of the Las Palmas team UD Las Palmas betwee… | Paco Jémez | Pako Ayestarán | correct / sai | wrong / sai | **không** | | danh sách huấn luyện viên 2017 mơ hồ về tháng |
| 52 | A1 | valid | between Feb 1924 and Oct 1928, who was fernand braudel working for? | University of Algiers | University of Algiers | correct / đúng | correct / đúng | có | |  |
| 53 | A1 | valid | Which Habsburg ruler owned The Arnolfini Marriage in Feb 1518? | Carlos II | Margaret of Austria | correct / sai | correct / sai | có | |  |
| 54 | A5 | test_clean | Which railway had favored the use of the Penn Railroad class E44 in Ju… | The Pennsylvania | (từ chối) | refusal / sai | refusal / sai | có | |  |
| 55 | A3 | valid | what is the heritage name of La Fortaleza in Jan 1965 | United States National Historic Landmark | United States National Historic Landmark | correct / đúng | correct / đúng | có | |  |
| 56 | A2 | test_clean | What was the workplace locale of Russian Marxist Ludwig Christian Alex… | United States | New York City | partial / sai | partial / sai | có | |  |
| 57 | A3 | test_clean | New Zealand politician Michael Cullen had what role in Aug 2000? | Deputy Prime Minister | Minister of Finance | correct / sai | correct / sai | có | |  |
| 58 | A4 | valid | What was The Exchange designed as between Aug 1974 and Nov 1974? | National Historic Landmark | (từ chối) | refusal / sai | refusal / sai | có | |  |
| 59 | A5 | valid | Philip A. Kuhn was employed by what in Aug 1956? | United States Army | United States Army | correct / đúng | correct / đúng | có | |  |
| 60 | A1 | test_clean | Who hosted the talk show The Cycle in Nov 2012? | Krystal Ball / Steve Kornacki / S . E . … | Krystal Ball, Touré, Steve Kornacki, S.E… | correct / đúng | correct / đúng | có | |  |
| 61 | A5 | valid | The Federation of the Greens had what chair between Sep 1995 and Dec 1… | Franco Corleone | Carlo Ripa di Meana | wrong / sai | wrong / sai | có | |  |
| 62 | A5 | test_clean | What was the first capital of the now disestablished county of Klamath… | Trinidad | Trinidad | correct / đúng | correct / đúng | có | |  |
| 63 | A2 | test_clean | The MP Richard Sanderson held which political role after Jun 1843? | Member of Parliament ( MP ) | (từ chối) | refusal / sai | refusal / sai | có | |  |
| 64 | A1 | test_clean | What was the military branch of Herbert Schultze in Jul 1935? | Kriegsmarine | Reichsmarine | wrong / sai | wrong / sai | có | |  |
| 65 | A2 | test_clean | between Jan 2014 and Mar 2014 which channel could Bingolotto be watche… | TV4 Plus | Sjuan | correct / sai | correct / sai | có | |  |
| 66 | A2 | valid | Which club side worked with Italian professional football manager Sarr… | Empoli | Napoli | wrong / sai | correct / sai | **không** | | 'after Dec 2013': Empoli (ngay sau) hay Napoli (sau 2015)? |
| 67 | A4 | test_clean | The Ohio city of Loveland had which person as its chair before Feb 201… | Mark Fitzgerald | (từ chối) | refusal / sai | refusal / sai | có | |  |
| 68 | A4 | test_clean | What was the official title given to the U.S. Navy's VP-25 in Aug 1946… | VP-25 | Patrol Squadron 25 (VP-25) | wrong / đúng | correct / đúng | **không** | | Claude chấm correct theo gold, nhưng theo luật 6 phải wrong (đội giải thể 6/1946); nhãn của Claude chưa sửa |
| 69 | A3 | valid | Which famous French painter worked in Hull between May 1720 and Nov 17… | Hull | James Parmentier | correct / sai | wrong / sai | **không** | | gold không phải đáp án; passage không nêu năm 1720 |
| 70 | A1 | valid | What football team did Sherif Ashraf play for between Dec 2014 and 201… | El-Gouna | El Mokawloon SC | wrong / sai | correct / sai | **không** | | 'between Dec 2014 and 2015': El-Gouna hay El Mokawloon (8/2015)? |
| 71 | A4 | valid | Which person was the managing director of the MPIA between May 2001 an… | Thomas Henning | Hans-Walter Rix | wrong / sai | wrong / sai | có | |  |
| 72 | A2 | test_clean | What was Reinhard Scheer's title between Apr 1906 and Jul 1906? | Kapitän zur See | Kapitän zur See | correct / đúng | correct / đúng | có | |  |
| 73 | A1 | valid | What was the building originally known as the Fuller Building designat… | National Historic Landmark | New York City landmark | wrong / sai | wrong / sai | có | |  |
| 74 | A2 | test_clean | The British engineer Oliver Bulleid was an employee of where in 1959? | Córas Iompair Éireann | Córas Iompair Éireann | wrong / đúng | wrong / đúng | có | |  |
| 75 | A3 | test_clean | The Spanish football team Unión Deportiva Las Palmas, S.A.D. was coach… | Paco Herrera | Sergio Lobera | wrong / sai | wrong / sai | có | |  |
| 76 | A3 | test_clean | At which museum was the Lockheed Model 8 Sirius flown by Charles and A… | Smithsonian Institution | National Museum of the United States Air… | wrong / sai | wrong / sai | có | |  |
| 77 | A2 | valid | What was the country of registry for HMAS Cairns (J183), one of 60 Bat… | Netherlands | (từ chối) | refusal / sai | refusal / sai | có | |  |
| 78 | A3 | valid | The Air Armament Center had been officially named what between Feb 194… | Air Proving Ground Command | (từ chối) | refusal / sai | refusal / sai | có | |  |
| 79 | A2 | valid | Who did dutch politician lubbers work for between Dec 1972 and 1973? | Christian Employers Association ( NCW ) | Christian Employers Association (NCW) | correct / đúng | correct / đúng | có | |  |
| 80 | A5 | valid | The seat of government of Florence was located in where in Aug 1856? | Grand Dukes of Tuscany | (từ chối) | refusal / sai | refusal / sai | có | |  |
| 81 | A4 | valid | Who did the widow of Robert Sallee James wed between Sep 1856 and Sep … | Benjamin Simms | Reuben Samuel | wrong / sai | correct / sai | **không** | | cả đáp án lẫn gold đều không cưới vào 9/1856 |
| 82 | A5 | valid | Who was the publisher of the Amber Dceless game between May 1994 and J… | Jeux Descartes | Phage Press | wrong / sai | wrong / sai | có | |  |
| 83 | A3 | valid | The Federation of the Greens had what chair between Sep 1995 and Dec 1… | Franco Corleone | Carlo Ripa di Meana | wrong / sai | wrong / sai | có | |  |
| 84 | A1 | valid | Which nation had control of the city Valloadolid in early 1710s? | Castile and León | (từ chối) | refusal / sai | refusal / sai | có | |  |
| 85 | A4 | valid | What type of planes were flown by Escadron de Chasse 1/2 Cigognes in e… | Mirage IIIE / Dassault Mirage 2000C | Mirage IIIE | correct / đúng | correct / đúng | có | |  |
| 86 | A5 | test_clean | Who was the commander of German submarine U-101 (1940) after Sep 1942? | Ernst von Witzendorff | Helmut Münster | wrong / sai | correct / sai | **không** | | 'after Sep 1942': Witzendorff đến 25/10 hay Münster sau đó? |
| 87 | A5 | valid | Tell me the place where James Lanier resided between Oct 1826 and May … | Madison , Indiana / New York | Madison, Indiana | correct / đúng | correct / đúng | có | |  |
| 88 | A5 | test_clean | The Spanish football team Unión Deportiva Las Palmas, S.A.D. was coach… | Paco Herrera | Sergio Lobera | wrong / sai | wrong / sai | có | |  |
| 89 | A4 | test_clean | USAFE-AFAFRICA had which location as its headquarters between Sep 1942… | Bushy Park | Bushy Park | correct / đúng | correct / đúng | có | |  |
| 90 | A1 | test_clean | The footballer born in 1961 named Mills coached what team before Aug 1… | Grantham Town | Grantham Town | correct / đúng | correct / đúng | có | |  |
| 91 | A5 | test_clean | What role did New Zealand politician Michael Cullen have before Aug 19… | MP for the Dunedin electorate of St Kild… | Associate Minister of Health | correct / sai | correct / sai | có | |  |
| 92 | A4 | test_clean | In the period of time after Feb 2004, Miss Cho Yoon-Sun studied at whi… | Columbia Law School | Sungshin Womens University | wrong / sai | wrong / sai | có | |  |
| 93 | A2 | valid | Which company developed and manufactured the British Railways Class 15… | Yorkshire Engine Company / Clayton Equip… | British Thomson-Houston | wrong / sai | partial / sai | **không** | | BTH thiết kế, hai hãng kia chế tạo |
| 94 | A1 | test_clean | Arseny Mironov possessed which citizenship between Oct 1945 and Jul 19… | USSR | (từ chối) | refusal / sai | refusal / sai | có | |  |
| 95 | A1 | test_clean | Which person was the coach of the Las Palmas team UD Las Palmas betwee… | Paco Jémez | Manolo Márquez | wrong / sai | wrong / sai | có | |  |
| 96 | A3 | valid | what is the name of person who owned Newton D. Baker House after Jun 1… | Yolande Bebeze Fox | David W. Hudgens | wrong / sai | correct / sai | **không** | | 'after Jun 1988': Fox ngay sau, Hudgens từ 2017 |
| 97 | A3 | test_clean | between Mar 2005 and Jun 2006, what team received coaching from previo… | Alfreton Town | Alfreton Town | correct / đúng | correct / đúng | có | |  |
| 98 | A4 | valid | Who was the Slovenian professional football manager of the professiona… | Slaviša Stojanovič | Slaviša Stojanovič | correct / đúng | correct / đúng | có | |  |
| 99 | A3 | test_clean | What special status was the Elgin and Winter Garden Theatres granted i… | Ontario Heritage Foundation | (từ chối) | refusal / sai | refusal / sai | có | |  |
| 100 | A2 | valid | In the stretch of time between Apr 1967 and Oct 1967, what job did Lis… | military commander of the Eastern Milita… | military commander of the Eastern Milita… | correct / đúng | correct / đúng | có | |  |
