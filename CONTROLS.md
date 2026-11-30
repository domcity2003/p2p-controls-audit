# Control matrix: purchase-to-pay (BPI Challenge 2019 data)

One row per control tested on 100% of the items. 'Last run' is read from the code's output.
Frequency and owner role describe how the control would be run in a real company; the log does not name roles. 'Type' notes how the control works; the test here is always detective.

| Control ID | Risk | Type | Frequency | Owner role | Evidence | Test | Last run (exceptions / tested, EUR exposure) |
|---|---|---|---|---|---|---|---|
| P2P-01 | Paying for goods that were never received (3-way match failure) | Preventive (system three-way match) | Every payment | AP supervisor | 'Clear Invoice' event with a net goods-receipt count of zero | Items in 3-way categories with a payment and no net goods receipt | 674 / 183,374 (0.37%), EUR 1.2M |
| P2P-02 | Invoice booked before receipt where GR-based invoice verification should block it | Preventive (system setting) | Every invoice | AP supervisor | 'Record Invoice Receipt' sequenced before the first 'Record Goods Receipt' | GR-based items where first invoice receipt precedes first goods receipt | 0 / 11,128 (0.00%), EUR 0.0M |
| P2P-03 | Invoice booked against a PO value that no longer matches the original order | Detective | Monthly | Procurement controller | Item net value at first invoice receipt vs at PO creation | Items where the two values differ (log has no separate invoice amount) | 1,502 / 211,379 (0.71%), EUR 4.4M |
| P2P-04 | Purchase committed without an approved PO (after-the-fact PO) | Detective | Monthly | Procurement controller | Vendor invoice date vs PO creation timestamp | Vendor invoice dated more than 1 day before the PO was created | 3,502 / 209,946 (1.67%), EUR 48.1M |
| P2P-05 | Price altered after goods or invoice were already booked, bypassing approval | Detective | Monthly | Procurement controller | 'Change Price' event sequenced after first goods or invoice receipt | Items with at least one such price change | 3,406 / 235,488 (1.45%), EUR 95.0M |
| P2P-06 | Quantity altered after receipt, hiding over- or under-delivery | Detective | Monthly | Procurement controller | 'Change Quantity' event sequenced after first goods or invoice receipt | Items with at least one such quantity change | 2,866 / 235,488 (1.22%), EUR 24.8M |
| P2P-07 | One person can order and book the invoice (segregation of duties) | Preventive (role design), detective test | Quarterly | Internal audit | User IDs on 'Create Purchase Order Item' and 'Record Invoice Receipt' | Items where a human user appears on both steps | 0 / 188,576 (0.00%), EUR 0.0M |
| P2P-08 | One person can confirm receipt and book the invoice (segregation of duties) | Preventive (role design), detective test | Quarterly | Internal audit | User IDs on 'Record Goods Receipt' and 'Record Invoice Receipt' | Items where a human user appears on both steps | 0 / 171,829 (0.00%), EUR 0.0M |
| P2P-09 | One person can order and confirm receipt of the same goods (segregation of duties) | Preventive (role design), detective test | Quarterly | Internal audit | User IDs on 'Create Purchase Order Item' and 'Record Goods Receipt' | Items where a human user appears on both steps | 5,149 / 184,356 (2.79%), EUR 84.9M |
| P2P-10 | One person can book an invoice and release its payment (segregation of duties) | Preventive (role design), detective test | Quarterly | Internal audit | User IDs on 'Record Invoice Receipt' and 'Clear Invoice' | Items where a human user appears on both steps | 2,526 / 169,525 (1.49%), EUR 61.5M |

Supporting analytic tests (not controls): duplicate-payment candidates, Benford first-digit test, attribute sampling against the census, GR/IR accrual and ageing. See README.
