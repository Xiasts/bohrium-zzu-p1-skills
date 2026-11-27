# Efficient Sparse Attention for Long-Context Molecular Graphs

Abstract: We introduce SparseMol, a linear-complexity attention layer for molecular property prediction.

## 1. Introduction

Standard graph transformers incur O(N^2) memory, limiting inputs to 512 atoms.

## 2. Methods

We apply k-nearest neighbor radius cutoff r = 5.0 A under periodic boundary conditions at 300 K.

## 3. Results

On QM9, SparseMol achieves MAE = 0.012 eV, outperforming baseline (0.019 eV) by 36.8%.

## 4. Limitations

Performance degrades when r < 3.0 A or on disordered amorphous polymers outside the crystalline training domain.
