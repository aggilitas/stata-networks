# Replication package of the information sufficiency article

Replication package of the article "Exact Measurement under Partial Observation: Information Sufficiency Criteria and
Invariant Network Constructions" by Necmi Talay, Hakan Acaroğlu, Aslıhan Günal and Fausto Pedro García Márquez. The
folder holds the files of Supplementary Software 1 of the article, without its copy of netcalc and without the notes
of its README on the journal submission.

- `replication_package/` holds the published data as used, the code of every step of the application, of the
  synthetic exercises, of the algebraic checks of Supplementary Section S1.7 and of the comparison with totals
  restricted to the regression subnet (Supplementary Sections S7.4 and S8.4), the log of the Stata run and the
  result files. Its README.md describes every file and the run order.

The networks are built with netcalc 2.0.0 at commit 6012f3f of this repository (branch `main`):

    net install netcalc, from("https://raw.githubusercontent.com/aggilitas/stata-networks/6012f3fbaa2e79eac6735d2cde2f05af8f72c66a/")

The repository has since moved to netcalc 2.2.0, which asks for the complete panel of rows and joins only networks
that have the same rows. `estimation.do` was written for netcalc 2.0.0 and is run with the version that the line
above installs.
