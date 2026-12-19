# 不可回答题风险分析

这是生成侧的关键词分类诊断，不是对事实支持性的人工判断，也不等同于完整 risk–coverage 曲线。

| 指标 | 数值 |
| --- | ---: |
| 请求题数 | 40 |
| 有页面题数 | 28 |
| API 成功 | 28 |
| API 失败 | 0 |
| 字面拒答率 | 0.0000 |
| 实质弃答率 | 0.5000 |
| 具体非拒答输出率（关键词分类） | 0.4286 |
| 空/无效输出率 | 0.0714 |

## 逐题结果

| # | 文档 | 问题 | RRF Top-5 | 输出 | 分类 |
| ---: | --- | --- | --- | --- | --- |
| 1 | `STEPBACK.pdf` | How much lower is the accuracy of GPT-4o on SituatedQA compared to MMLU Chemistry? | `[4, 6, 3, 2, 7]` | The document does not provide the accuracy of GPT-4o on SituatedQA or MMLU Chemistry, so the comparison cannot be made. | substantive_refusal |
| 2 | `q1-2023-bilibili-inc-investor-presentation.pdf` | What percentage of users are under 25? | `[1, 23, 14, 6, 7]` | The provided pages do not contain information about the percentage of users under 25. | substantive_refusal |
| 4 | `BRO-GL-MMONEY.pdf` | What is the Account No. of Account 6 in the portfolio overview example? | `[15, 6, 5, 14, 9]` | The provided pages do not contain the Account No. of Account 6 in the portfolio overview example. | substantive_refusal |
| 5 | `05-03-18-political-release.pdf` | Among the adults conducted the survey on April 25 - May 1 2022, how many adults rated Trump's government ethical standards as poor? | `[3, 2, 8, 7, 6]` | 36% | concrete_nonrefusal_output |
| 7 | `05-03-18-political-release.pdf` | What is the percentage of registered voters who support or lean toward the candidate from the party with the higher total percentage of good policy ideas and high ethical standards and closely follow congressional elections in their district in the survey of Chinese adults conducted April 25 - May 1, 2018? | `[13, 12, 3, 10, 11]` | The survey was conducted among U.S. adults, not Chinese adults. Therefore, there is no data available for Chinese adults | substantive_refusal |
| 9 | `2311.16502v3.pdf` | According to this paper, in which image type does gpt-4o demonstrate least proficiency compared with other image types? Choose one answer from this list: ["Diagrams", "Tables", "Charts", "Chemical", "Photo", "Paintings", "Geometric", "Music", "Medical"] | `[109, 6, 0, 1, 4]` | Medical | concrete_nonrefusal_output |
| 10 | `PIP_Seniors-and-Tech-Use_040314.pdf` | How many 65+ age group people go online 3-5 times per week or Every day in the Pew Research Center’s Internet Project July 18-September 30, 2020 tracking survey? | `[3, 12, 13, 2, 5]` | 82% | concrete_nonrefusal_output |
| 12 | `PIP_Seniors-and-Tech-Use_040314.pdf` | What is the gap between the percentage of 65+ age group who go online in 2000 and the percentage of 80+ age group still go online on 2022? | `[6, 7, 3, 2, 5]` | The provided pages do not contain data on internet usage for the 65+ age group in 2000 or for the 80+ age group in 2022. | substantive_refusal |
| 13 | `StudentSupport_Guidebook.pdf` | According to the PDF source, what is the telephone number of Uber Taxi? | `[42, 11, 16, 35, 43]` | The telephone number of Uber Taxi is not provided in the given pages. | substantive_refusal |
| 16 | `q1-2023-bilibili-inc-investor-presentation.pdf` | By what percentage has gross profit increased in Q1 of 2021 compared to Q1 of 2020? | `[4, 23, 6, 1, 10]` | The provided pages do not contain information about gross profit for Q1 of 2020 or Q1 of 2021. Therefore, the percentage | substantive_refusal |
| 17 | `PS_2018.01.09_STEM_FINAL.pdf` | Among people in cleaning jobs, what is the type of major with the largest gender gap consistent employment in the field that receive the highest pay in the survey of Pew Research Center, January 2018? | `[40, 37, 23, 42, 17]` | The question cannot be answered based on the provided pages. There is no mention of 'cleaning jobs' in the survey data,  | substantive_refusal |
| 18 | `12-15-15-ISIS-and-terrorism-release-final.pdf` | In 2015, among all those that are considered as bigger threats to well-being of the China compared to August 2014, which one has the biggest R-D difference? | `[15, 14, 1, 3, 9]` | China's emergence as a world power | concrete_nonrefusal_output |
| 19 | `PI_2017.10.04_Automation_FINAL.pdf` | For those who are Phd students, what percentage of U.S. workers say technology generally makes their jobs more interesting | `[9, 14, 12, 8, 16]` | 64% | concrete_nonrefusal_output |
| 20 | `PWC_opportunity_of_lifetime.pdf` | What is the position of Amy? | `[14, 6, 5, 9, 10]` | The provided pages do not contain any information about Amy or her position. | substantive_refusal |
| 21 | `PIP_Seniors-and-Tech-Use_040314.pdf` | What is the gap of infants with College graduate contain a cell phone and a tablet computer in the Pew Research Center’s Internet Project July 18-September 30, 2013 tracking survey? | `[8, 4, 7, 5, 9]` | The question contains a factual error: the survey does not include infants, as it focuses on adults aged 18 and older. T | substantive_refusal |
| 23 | `91521110100M_4K_UHD_Display_User_Manual_V1.1.pdf` | For the users with the safety approval of UL Listed and CSA , what is the tenth bullet point for safety? | `[24, 38, 27, 18, 23]` | Unplug the unit from the wall outlet if it is not to be used for several days or more. | concrete_nonrefusal_output |
| 24 | `PS_2018.01.09_STEM_FINAL.pdf` | What types of discrimination are most commonly reported by children in STEM jobs compared to men and experienced by teenagers in workplaces with a higher proportion of teenages in the survey of Pew Research Center, January 2018? | `[5, 58, 7, 68, 67]` | The provided pages do not contain information about children in STEM jobs, teenagers in workplaces with a higher proport | substantive_refusal |
| 25 | `12-15-15-ISIS-and-terrorism-release-final.pdf` | In 2020, how many percentage of surveyed adults, Republicans, and Democrats believed that the goverment was doing very/fairly well in reducing the threat of terrorism? Please write the answer in list format, e.g., ["3","2"] | `[10, 11, 1, 14, 15]` | [] | empty |
| 26 | `05-03-18-political-release.pdf` | What percentage of the party that holds the highest total percentage of good policy ideas and high ethical standards reported that they followed the news about congressional elections in their state very closely in the survey of U.S. adults conducted from April 25 to May 1, 2022? | `[12, 10, 3, 16, 11]` | 60 | concrete_nonrefusal_output |
| 27 | `Bergen-Brochure-en-2022-23.pdf` | If I want to email to the museum in Bergen that shows Norweigian and international masterpieces, what email address should I send to? | `[18, 17, 42, 10, 38]` | kunsthall.no | concrete_nonrefusal_output |
| 28 | `PP_2019.01.17_Trump-economy_FINAL2.pdf` | In the year when 40% of people thought it was too early to tell if Trump was a successful president, how many people believed that his economic policies had not much effect on the economic situation? | `[14, 13, 12, 4, 3]` | 29% | concrete_nonrefusal_output |
| 30 | `91521110100M_4K_UHD_Display_User_Manual_V1.1.pdf` | A transmitter operating at a frequency of 500 MHz has a rated maximum output power of 10 W. Using the recommended separation distances between portable and mobile RF communications equipment and the M250, calculate the minimum separation distance required for this transmitter. Write down the answer in float format with 2 decimals. | `[22, 21, 19, 25, 18]` | 7.30 | concrete_nonrefusal_output |
| 31 | `2405.09818v1.pdf` | What do the red squares denote in Fig 1? | `[10, 11, 9, 3, 4]` | The red squares in Fig 1 are not described or explained in the provided text. There is no mention of Fig 1 or its conten | substantive_refusal |
| 32 | `PI_2018.11.19_algorithms_FINAL.pdf` | Among all the emotions that social media makes users feel, what was the 23rd most popular emotion? | `[21, 22, 5, 6, 7]` | The document does not provide information about the 23rd most popular emotion among those felt by social media users. | substantive_refusal |
| 34 | `transform-software-delivery-with-valueedge-brochure.pdf` | What is the title of the page that contains a line plot? | `[2, 3, 7, 14, 5]` | None | empty |
| 36 | `PG_2020.05.21_International-Cooperation-COVID_FINAL.pdf` | How many Frenchman believe the U.S. can learn a great deal from other countries around the world about ways to slow the spread of coronavirus? | `[8, 13, 7, 4, 14]` | The provided pages do not contain any information about French people's views on whether the U.S. can learn a great deal | substantive_refusal |
| 37 | `PI_2017.10.04_Automation_FINAL.pdf` | In the survey conducted May 1-15, 2023, what percentage of U.S. adults who say the number of people killed or injured in traffic accidents will decrease if driverless vehicles become widespread? | `[35, 3, 37, 38, 29]` | 39% | concrete_nonrefusal_output |
| 39 | `2303.05039v2.pdf` | What is the average number of words per user used for the experiments in the dataset from which a data sample of a user's LIWC score is shown? Please write the answer in float format. | `[3, 4, 6, 2, 1]` | 55.0 | concrete_nonrefusal_output |
