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

## Set up after install (in ERPNext)

1. Add the four companies (Setup → Company), with abbreviations.
2. In each company's chart of accounts, add: *Partner Billings Clearing* (liability), *VAT Collected for Partners* (liability), *Receivable – Partner Jobs* (receivable), *Partner Fee Income* (income).
3. Create each partner under **Executing Entity**, with its managing company and authorization letter.
4. Set **Group Sales Invoice** (and the other Group formats) as the default print format: Print Format → open it → *Set as default*.
5. On a project run for a partner, fill **Executing Entity (partner)**.

## Roadmap

- [x] Phase 1–3 foundations: Executing Entity, Business Line, Office Space, Staff Allocation, partner print formats and numbering, Partner Statement
- [ ] Staff Recharge Run (monthly cross-company recharge from timesheets and allocations)
- [ ] Partner clearing: route partner invoice income and VAT to the clearing accounts automatically
- [ ] Reports: staff utilization, inter-company balances, project profitability with recharges, occupancy
- [ ] Real Estate module (properties, units, leases, rent and service charges)
- [ ] Custom role-based user interface (Frappe UI) and staff phone app

## Status

Version 0.1.0. Written for ERPNext / Frappe / Frappe HR **version 16**. Not yet run on a live server: install on the **test** server first and report anything that fails.
