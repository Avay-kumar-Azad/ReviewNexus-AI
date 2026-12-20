# Measures by display folder

Ratios return blank on zero denominators. Prediction proportions use scored rows. Ranks compare selected groups meeting the threshold. Dates filter observed rows only. The model scores are independent of sample filters.

### Overview / Total Reviews

```dax
COUNTROWS('Reviews')
```

### Overview / Total Products

```dax
DISTINCTCOUNT('Reviews'[product_key])
```

### Overview / Total Platforms

```dax
DISTINCTCOUNT('Reviews'[platform])
```

### Overview / Total Categories

```dax
DISTINCTCOUNT('Reviews'[category])
```

### Overview / Known Brands

```dax
DISTINCTCOUNTNOBLANK('Reviews'[brand_key])
```

### Overview / Average Rating

```dax
AVERAGE('Reviews'[rating])
```

### Overview / Satisfied Reviews

```dax
CALCULATE([Total Reviews], KEEPFILTERS('Reviews'[rating] >= 4))
```

### Overview / Customer Satisfaction Percentage

```dax
DIVIDE([Satisfied Reviews],[Total Reviews])
```

### Overview / Dissatisfied Reviews

```dax
CALCULATE([Total Reviews], KEEPFILTERS('Reviews'[rating] <= 2))
```

### Overview / Dissatisfaction Percentage

```dax
DIVIDE([Dissatisfied Reviews],[Total Reviews])
```

### Overview / Review Share Percentage

```dax
DIVIDE([Total Reviews], CALCULATE([Total Reviews], ALLSELECTED()))
```

### Sentiment / Predicted Reviews

```dax
COUNTA('Reviews'[prediction])
```

### Sentiment / Positive Rating Proxy Reviews

```dax
CALCULATE([Total Reviews], KEEPFILTERS('Reviews'[proxy] = "Positive"))
```

### Sentiment / Positive Rating Proxy Percentage

```dax
DIVIDE([Positive Rating Proxy Reviews],[Total Reviews])
```

### Sentiment / ML Positive Reviews

```dax
CALCULATE([Total Reviews], KEEPFILTERS('Reviews'[prediction] = "Positive"))
```

### Sentiment / ML Positive Percentage

```dax
DIVIDE([ML Positive Reviews],[Predicted Reviews])
```

### Sentiment / Neutral Rating Proxy Reviews

```dax
CALCULATE([Total Reviews], KEEPFILTERS('Reviews'[proxy] = "Neutral"))
```

### Sentiment / Neutral Rating Proxy Percentage

```dax
DIVIDE([Neutral Rating Proxy Reviews],[Total Reviews])
```

### Sentiment / ML Neutral Reviews

```dax
CALCULATE([Total Reviews], KEEPFILTERS('Reviews'[prediction] = "Neutral"))
```

### Sentiment / ML Neutral Percentage

```dax
DIVIDE([ML Neutral Reviews],[Predicted Reviews])
```

### Sentiment / Negative Rating Proxy Reviews

```dax
CALCULATE([Total Reviews], KEEPFILTERS('Reviews'[proxy] = "Negative"))
```

### Sentiment / Negative Rating Proxy Percentage

```dax
DIVIDE([Negative Rating Proxy Reviews],[Total Reviews])
```

### Sentiment / ML Negative Reviews

```dax
CALCULATE([Total Reviews], KEEPFILTERS('Reviews'[prediction] = "Negative"))
```

### Sentiment / ML Negative Percentage

```dax
DIVIDE([ML Negative Reviews],[Predicted Reviews])
```

### Sentiment / Prediction Coverage Percentage

```dax
DIVIDE([Predicted Reviews],[Total Reviews])
```

### Sentiment / Rating Proxy and Prediction Agreement

```dax
DIVIDE(COUNTROWS(FILTER('Reviews','Reviews'[proxy]='Reviews'[prediction])),[Predicted Reviews])
```

### Markets / Amazon Reviews

```dax
CALCULATE([Total Reviews],KEEPFILTERS('Platforms'[platform]="Amazon"))
```

### Markets / Amazon Average Rating

```dax
CALCULATE([Average Rating],KEEPFILTERS('Platforms'[platform]="Amazon"))
```

### Markets / Amazon Satisfaction Percentage

```dax
CALCULATE([Customer Satisfaction Percentage],KEEPFILTERS('Platforms'[platform]="Amazon"))
```

### Markets / Flipkart Reviews

```dax
CALCULATE([Total Reviews],KEEPFILTERS('Platforms'[platform]="Flipkart"))
```

### Markets / Flipkart Average Rating

```dax
CALCULATE([Average Rating],KEEPFILTERS('Platforms'[platform]="Flipkart"))
```

### Markets / Flipkart Satisfaction Percentage

```dax
CALCULATE([Customer Satisfaction Percentage],KEEPFILTERS('Platforms'[platform]="Flipkart"))
```

### Markets / Satisfaction Difference in Percentage Points

```dax
IF([Amazon Reviews]>0 && [Flipkart Reviews]>0,100*([Amazon Satisfaction Percentage]-[Flipkart Satisfaction Percentage]))
```

### Products / Minimum Reviews

```dax
SELECTEDVALUE('Threshold'[minimum],10)
```

### Products / Product Review Count

```dax
IF([Total Reviews]>=[Minimum Reviews],[Total Reviews])
```

### Products / Eligible Satisfaction

```dax
IF([Product Review Count]>0,[Customer Satisfaction Percentage])
```

### Products / Eligible Rating

```dax
IF([Product Review Count]>0,[Average Rating])
```

### Products / Eligible Complaint Rate

```dax
IF([Product Review Count]>0,[Detected Complaint Rate])
```

### Products / Product Satisfaction Rank

```dax
IF(ISINSCOPE('Products'[product_label]) && [Product Review Count]>0,RANKX(FILTER(ALLSELECTED('Products'[product_label]),[Product Review Count]>0),[Customer Satisfaction Percentage],,DESC,Dense))
```

### Products / Category Satisfaction Rank

```dax
IF(ISINSCOPE('Categories'[category]) && [Product Review Count]>0,RANKX(FILTER(ALLSELECTED('Categories'[category]),[Product Review Count]>0),[Customer Satisfaction Percentage],,DESC,Dense))
```

### Complaints / Complaint-Flagged Reviews

```dax
COALESCE(DISTINCTCOUNT('Associations'[review_key]),0)
```

### Complaints / Complaint Associations

```dax
COUNTROWS('Associations')
```

### Complaints / Detected Complaint Rate

```dax
DIVIDE([Complaint-Flagged Reviews],[Total Reviews])
```

### Complaints / Complaint Association Share

```dax
DIVIDE([Complaint Associations],CALCULATE([Complaint Associations],ALLSELECTED('Issues')))
```

### Complaints / Reviews With Multiple Complaints

```dax
SUMX(VALUES('Associations'[review_key]),IF([Complaint Associations]>1,1,0))
```

### Complaints / Complaint Category Rank

```dax
IF(ISINSCOPE('Issues'[issue]),RANKX(ALLSELECTED('Issues'[issue]),[Complaint Associations],,DESC,Dense))
```

### Complaints / Cumulative Complaint Associations

```dax
VAR CurrentCount = [Complaint Associations] RETURN SUMX(FILTER(ALLSELECTED('Issues'[issue]),[Complaint Associations]>=CurrentCount),[Complaint Associations])
```

### Complaints / Cumulative Complaint Percentage

```dax
DIVIDE([Cumulative Complaint Associations],CALCULATE([Complaint Associations],ALLSELECTED('Issues')))
```

### Coverage / Dated Reviews

```dax
COUNT('Reviews'[observed])
```

### Coverage / Date Coverage Percentage

```dax
DIVIDE([Dated Reviews],[Total Reviews])
```

### Coverage / Monthly Review Count

```dax
IF(ISINSCOPE('Calendar'[period]),[Dated Reviews])
```

### Coverage / Previous Month Reviews

```dax
CALCULATE([Dated Reviews],DATEADD('Calendar'[day],-1,MONTH))
```

### Coverage / Monthly Review Change

```dax
IF([Previous Month Reviews]>0 && [Monthly Review Count]>0,[Monthly Review Count]-[Previous Month Reviews])
```

### Coverage / Missing Brand Reviews

```dax
CALCULATE([Total Reviews],KEEPFILTERS(ISBLANK('Reviews'[brand_key])))
```

### Coverage / Missing Brand Percentage

```dax
DIVIDE([Missing Brand Reviews],[Total Reviews])
```

### Coverage / Dated Complaint Rate

```dax
CALCULATE([Detected Complaint Rate],KEEPFILTERS(NOT ISBLANK('Reviews'[observed])))
```

### Model / Held-Out Accuracy

```dax
MAX('Evaluation'[accuracy])
```

### Model / Held-Out Macro F1

```dax
MAX('Evaluation'[macro_f1])
```

### Model / Neutral-Class F1

```dax
MAX('Evaluation'[neutral_f1])
```

### Model / Majority Baseline Accuracy

```dax
MAX('Evaluation'[baseline])
```

### Model / Latest Approved AI Insight Date

```dax
MAX('Briefs'[approved])
```

### Model / Insight Status

```dax
COALESCE(SELECTEDVALUE('Briefs'[summary]),"No approved brief · refresh only")
```

### Coverage / Sample Reviews

```dax
CALCULATE([Total Reviews],ALL())
```
