# Group ERP

Custom app for ERPNext v16 used by the group's companies (TekSphere Global Services, Datalytix, Merculis, Clustral, and any added later).

**Installing on your own server:** follow [deploy/INSTALL.md](deploy/INSTALL.md).

## What this app adds

| Feature | What it does |
| --- | --- |
| **Executing Entity** (partner) | A third-party company the group runs jobs for. Holds legal name, code, TIN, RC number, logo, signature, bank details, managing company and authorization letter with expiry date. |
| Partner jobs | Set the Executing Entity on a Project. Quotations, orders, delivery notes, invoices, POs, payments and journals linked to that project pick it up automatically. Blocks documents if the partner is inactive, its authorization has expired, or the wrong company is used. |
| Partner numbering | Partner documents get the partner's own sequence, e.g. `ABC-SINV-2027-0001`, `ABC-QTN-2027-0001`, `ABC-PO-2027-0001`. |
| Print formats | "Group Quotation", "Group Sales Order", "Group Delivery Note", "Group Sales Invoice", "Group Purchase Order". Print in the partner's name, logo, colour and bank details when an Executing Entity is set, and in the company's details otherwise. |
| **Business Line** | Accounting dimension on every transaction. Created with: IT Support, IT Consultancy, System Integration, Enterprise Solution Architecture, IT Supplies, General Contracting, Managed Services (MSP), Managed Customer Experience Center, Shared Office Space, Real Estate. Add more any time. |
| **Office Space** | Desks, offices and meeting rooms per company, with status, customer, subscription and dates. |
| **Staff Allocation** | Fixed split of an employee's time across companies (must total 100%, no overlapping periods). Feeds the staff recharge. |
| Partner Statement report | Everything recorded for one partner in one company, by account, with opening and closing balances. |
| **Partner accounts** | Partner sales invoices post to the company's *Partner receivable*, *Partner billings clearing* and *VAT collected for partners* accounts; partner bills post to *Partner costs clearing*. Set these once per company (Company → Partner accounts). Partner documents are blocked until they are set. |
| **Staff Recharge Run** | Monthly, per employing company. *Get lines to recharge* collects: timesheet hours on other companies' projects (hours × hourly cost), Staff Allocation splits (monthly cost × share), and expense claims on other companies' projects (at cost). Adds your markup to staff time. On submit it creates and submits one inter-company invoice per receiving company and drafts the matching bill there. Each timesheet row and expense claim is recharged only once. |
| **Partner Settlement** | Per partner and period: billed (net of VAT), costs, the group's fee (% from the partner record, or fixed) and the net due to the partner. On submit, a journal moves the fee from *Partner billings clearing* to *Partner fee income*. |
| **Real Estate** | *Property* → *Property Unit* → *Lease*. Submitting a lease marks the unit Let. Every day the system drafts rent and service charge invoices that are due (monthly, quarterly, half-yearly or yearly, tagged Business Line "Real Estate") and expires ended leases, freeing the unit. Leases can be terminated early. |
| Reports | **Staff Utilization** (hours, billable %, time for other companies and partner jobs, chart), **Inter-company Balances** (owed to / owed by each sister company, with a difference column to reconcile), **Group Project Profitability** (revenue, recharged staff cost, other costs, margin; filter by company, partner, business line), **Space Occupancy** (shared office spaces and real estate units). |

## Set up after install (in ERPNext)

1. Add the four companies (Setup → Company), with abbreviations.
2. In each company's chart of accounts, add: *Partner Billings Clearing* (liability), *VAT Collected for Partners* (liability), *Receivable – Partner Jobs* (receivable), *Partner Fee Income* (income).
3. Create each partner under **Executing Entity**, with its managing company and authorization letter.
4. Fill the **Partner accounts** section on each Company with the accounts from step 2 (plus *Partner fee income account*), and set each partner's *Group fee (%)*.
5. For the staff recharge: create a non-stock service Item "Staff Services Recharge"; for each company create an internal Customer and internal Supplier representing it (tick *Is Internal Customer/Supplier*, set *Represents Company*, allow the other companies); set *Monthly cost for recharge* on each employee who works across companies (or an Activity Cost per employee).
6. Set **Group Sales Invoice** (and the other Group formats) as the default print format: Print Format → open it → *Set as default*.
7. For Real Estate at Clustral: create non-stock service Items "Rent" and "Service Charge", then Properties, Units and Leases.
8. On a project run for a partner, fill **Executing Entity (partner)**.

## Roadmap

- [x] Phase 1–3 foundations: Executing Entity, Business Line, Office Space, Staff Allocation, partner print formats and numbering, Partner Statement
- [x] Staff Recharge Run (monthly cross-company recharge from timesheets, allocations and expense claims)
- [x] Partner clearing: route partner invoice income, VAT and costs to the partner accounts automatically
- [x] Partner Settlement: move the group's fee from clearing to income, show net due to partner
- [x] Reports: staff utilization, inter-company balances, project profitability with recharges, space occupancy
- [x] Real Estate module (properties, units, leases, automatic rent and service charge invoices)
- [ ] Custom role-based user interface (Frappe UI) and staff phone app

## Status

Version 0.3.0. Written for ERPNext / Frappe / Frappe HR **version 16**. Not yet run on a live server: install on the **test** server first and report anything that fails.
