# Title: Graph Neural Networks for Catalyst Discovery

Abstract: We propose a Graph Neural Network (GNN) framework for predicting adsorption energies. The GNN reduces Root Mean Square Error (RMSE) to 0.14 eV, representing a 28.4% improvement over baseline [1].

## 1. Introduction

Traditional DFT pipelines do not scale to 10000 candidate alloys without surrogate screening [2]. As illustrated in Fig. 1, our GNN requires only atomic coordinates and does not rely on hand-crafted descriptors.

## 2. Results

Table 1 shows that RMSE stays below 0.15 eV across all 3 test splits [1]. However, accuracy decreases when coordination numbers are omitted.
