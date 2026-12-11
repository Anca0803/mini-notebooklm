# Context sent to the LLM

Source: data/openstax_1-7_financial_instruments.md  
Context method: keyword retrieval  
Sections sent: S2, S3, S4, S5, S6, S7, S8, S9, S10, S11, S12, S13, S14, S15, S16, S17, S18, S19

## Full prompt (system + user)

```text
[SYSTEM]
You are a careful finance teacher who writes quizzes from course material.

RULES
1. Use ONLY facts that appear in the SOURCE CONTEXT. Do not add outside knowledge.
2. Every question must be answerable from one section of the source. Put that section id in
   "source_section" and copy the supporting words exactly into "evidence_quote".
3. Exactly one option is correct. Wrong options must be plausible but clearly wrong
   according to the source.
4. Write in plain English for this audience: Adult beginners taking an introductory finance course (no prior finance knowledge, English as a working language).
5. If the source does not contain enough information for the requested number of
   questions, or the task asks about something the source does not cover, write fewer
   questions and list the missing topics in "not_covered". Never invent facts.
6. Reply with ONE valid JSON object that follows this schema and nothing else
   (no markdown fences, no commentary):
{
  "title": "string - short quiz title",
  "audience": "string",
  "questions": [
    {
      "id": 1,
      "question": "string",
      "options": {"A": "string", "B": "string", "C": "string", "D": "string"},
      "answer": "A | B | C | D",
      "explanation": "string - 1-2 sentences, why the answer is correct",
      "source_section": "string - section id such as S3",
      "evidence_quote": "string - an EXACT sentence or phrase copied from that section (max 25 words)"
    }
  ],
  "not_covered": ["string - topics asked for in the task that the source does not cover"]
}

[USER]
TASK
Create a multiple-choice quiz that checks whether a beginner understands the difference between money market and capital market instruments and the main features of each instrument.
Target number of questions: 8.

SOURCE CONTEXT (sections are labelled [S1], [S2], ...)
<<<
[S2] (Learning Outcomes)
By the end of this section, you will be able to:

[S3] (Learning Outcomes)
Differentiate between money and capital markets.
List money market instruments.
List capital market instruments.

[S4] (Money Markets and Instruments)
The money market is the market for short-term, low-risk, highly liquid securities. “Short-term” refers to money market securities having maturities of less than one year–sometimes as short as overnight. “Low risk” specifically means that the probability of default by the issuer is very unlikely. Defaulting on money market instruments is not unheard of, but it is very rare. “High liquidity” means that money market instruments can generally be sold in a secondary market very quickly and at or near their current market value. Finally, money market securities are homogeneous, meaning that within an issue of securities, a single instrument is not unique. For example, if you purchase 13-week T-bills issued in the first week of January, each bill is identical to any other in the issue. Compare that to the purchase of physical assets such as a car or house, where each of the assets sold has some unique feature or measure of quality.

[S5] (Money Markets and Instruments)
Financial institutions, corporations, and governments that have short-term borrowing and/or lending needs issue securities in the money market. Most of the transactions are quite large, with typical amounts in excess of $100,000. These large transactions are the norm when trading federal funds, repurchase agreements, commercial paper, or negotiable certificates of deposit. Our sample company, Bacon Signs, was much too small to participate directly in the money market. However, Bacon Signs’ borrowing rates were affected by changes in the money market. Treasury bills are also a very important component of the money market, and they trade in smaller amounts starting at $10,000 per T-bill.

[S6] (Money Markets and Instruments)
Treasury bills (T-bills), are short-term debt instruments issued by the federal government. T-bills are auctioned weekly by the Treasury Department through the trading window of the Federal Reserve Bank of New York. The federal government uses T-bills to meet short-term liquidity needs. T-bills have very short maturities and a broad secondary market and are default-risk free. T-bills are also exempt from state and local income taxes. As a result, they carry some of the lowest effective interest rates on publicly traded debt securities. In addition to the regular auction of new T-bills, there is also an active secondary market where investors can trade used or previously issued T-bills. Since 2001, the average daily trading volume for T-bills has exceeded $75 billion.

[S7] (Money Markets and Instruments)
Commercial paper (CP) is a short-term, unsecured debt security issued by corporations and financial institutions to meet short-term financing needs such as for inventory and receivables. For example, credit card companies use commercial paper to finance credit card payments. Commercial paper has a maturity of one to 270 days. The short maturity reduces SEC oversight. The lesser oversight and the unsecured nature of CP means that only highly rated firms are able to issue the uninsured paper. The default rate on commercial paper is typically low, but default rates did increase into the double-digit range during the financial crisis of 2008.

[S8] (Money Markets and Instruments)
Commercial paper typically carries a minimum face value of $100,000 and sells at a discount with the face value as the repayment amount. Corporations and financial institutions, not the government, issue commercial paper; thus, returns are taxable. Further, unlike T-bills, there is not a robust secondary market for CP. Most purchasers are large, such as mutual fund investment companies, and they tend to hold commercial paper until maturity.

[S9] (Money Markets and Instruments)
Negotiable certificates of deposit (NCDs) are very large CDs issued by financial institutions. They are redeemable only at maturity, but they can and often do trade prior to maturity in a broad secondary market. NCDs, or jumbo CDs, are so called because they sell in increments of $100,000 or more. However, typical minimums amounts are $1,000,000 with a maturity of two weeks to six months.

[S10] (Money Markets and Instruments)
NCDs differ in some important ways from the typical CD you may be familiar with from your local bank or credit union. The typical CD has a maturity date, interest rate, and face amount and is protected by deposit insurance. However, if an investor wishes to cash out prior to maturity, they will incur a substantial penalty from the issuer (bank or credit union). An NCD also has a maturity date and amount but is much larger than a regular CD and appeals to institutional investors. The principal is not insured. When the investor wishes to cash out early, there is a robust secondary market for trading the NCD. The issuing institution can offer higher rates on NCDs compared to CDs because they know they will have use of the purchase amount for the entire maturity of the NCD. The reserve requirements on NCDs by the Federal Reserve are also lower than for other types of deposits.

[S11] (Money Markets and Instruments)
The market for federal funds is notable because the Federal Reserve targets the equilibrium interest rate on federal funds as one of its most important monetary policy tools. The federal funds market traditionally consists of the overnight borrowing and lending of immediately available funds among depository financial institutions, notably domestic commercial banks. The participants in the market negotiate the federal funds interest rate. However, the Federal Reserve effectively sets the target interest rate range in the federal funds market by controlling the supply of funds available for use in the market. Many of the borrowing and lending rates in our economy are a direct function of the federal funds rate.

[S12] (Capital Markets and Instruments)
The capital market is the market for longer-term financial instruments. The capital market is similar to the money market. However, maturities are longer, default risk varies to a greater degree from low to high, and liquidity is less certain, as is the homogeneity of the financial instruments. Broadly, we separate capital market instruments into debt instruments traded in the bond markets and equity securities traded on the stock markets.

[S13] (Capital Markets and Instruments)
The federal government issues Treasury notes and bonds to raise money for current spending and to repay past borrowing. The size of the Treasury market is quite large, as the US federal government over the years has accumulated a total indebtedness of over $28 trillion.

[S14] (Capital Markets and Instruments)
Treasury notes are US government debt instruments with maturities of 2 to 10 years. The Treasury auctions notes on a regular basis, and investors may purchase new notes from TreasuryDirect.gov in the same way they would a T-bill. T-notes differ from T-bills in that they are longer term, pay semiannual coupon interest payments, and pay the par or face value of the note at maturity. Upon issue of a note, the size, number, and timing of note payments is fixed. However, prices do change in the secondary market as interest rates change. Like T-bills, T-notes are generally exempt from state and local taxes. There is an active secondary market for Treasury notes.

[S15] (Capital Markets and Instruments)
Longer-term Treasury issues, Treasury bonds, have maturities of 20 or 30 years. T-bonds are like T-notes in that they pay semiannual coupon interest payments for the life of the security and pay the face value at maturity. They are longer term than notes and typically have higher coupon rates.

[S16] (Capital Markets and Instruments)
State and local governments and taxing districts can issue debt in the form of municipal bonds (“munis”). Local borrowing carries more risk than Treasury securities, and default or bankruptcy is unlikely but possible. Thus, munis have ratings that run a spectrum similar to that of corporate bonds in that they receive a bond rating based on the perceived default risk. The defining feature of municipal bonds is that some interest payments are tax-free. Interest on munis is always exempt from federal taxes and sometimes exempt from state and local taxes. This makes them very attractive to investors in high income brackets.

[S17] (Capital Markets and Instruments)
Just as governments borrow money in the long-term from investors, so do corporations. A corporation often issues bonds for longer-term financing. Bond contracts identify very specific terms of agreement and outline the rules for the order, timing, and amount of contractual payments, as well as processes for when one or more of the required activities lapse. A bond contract, known as an indenture, includes both standard “boilerplate” contract language and specific conditions unique to a particular issue. Because of these non-standardized features of a bond contract, the secondary market for trading used bonds typically requires a broker, dealer, or investment company to facilitate a trade.

[S18] (Capital Markets and Instruments)
An important goal of business executives is to maximize the owners’ wealth. For corporations, shares of stock represent ownership. Stocks are difficult to price compared to bonds. Bonds have contracts that specify the number and amount of all payments made by the firm to the purchasers of bonds. Stock cash flows are far more uncertain than bond cash flows. Stocks might or might not have periodic dividend payments, and an investor can plan to sell the stock at some point in the future. However, no contract guarantees the size of the dividends or the time or resale price of the stock. Thus, the cash flows from stock ownership are more uncertain and risky than cash flows from bonds.

[S19] (Capital Markets and Instruments)
Ownership of corporations is easily transferable if a company’s stock trades in one of the organized stock exchanges or in the over-the-counter (OTC) market. Most of the trading consists of used or previously issued stocks in the over-the-counter market and organized exchanges. The two largest stock exchanges in the world are the New York Stock Exchange (NYSE) and the NASDAQ. Both exchanges are located in the United States.
>>>

Return the JSON object now.
```
