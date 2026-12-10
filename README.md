# Project 4: Knapsack (CS 415)

## Group Members
- Luis Cortes
- Ryan Brogan

## Requirements
- Python >= 3.10

## Usage

```
python main.py <prefix> [--k (K)] [--hash (vanilla,bit)]
```

- prefix: integer prefix of the test data file, for example '7' reads 'KnapsackTestData/p07_c.txt', 'p07_w.txt', 'p07_v.txt' and '10' reads 'p10_*.txt'.
- --k: optional override for the number of hash table buckets used in Task 1c. The default is max(n, (n * W) // 10).
- --hash: optional choice of hash function for Task 1c. the simple hash 'vanilla' is the default and uses h(i, j) = ((i - 1) * W + j) mod k. 'bit' uses the bit hash from the project instructions.

Examples:

```
python main.py 1
python main.py 7
python main.py 8 --k 100000
python main.py 8 --hash bit
```

or

```
python3 main.py 1
```

## Output

For a given prefix the program prints the optimal value, the subset of items that achieve it and the total number of basic operations for each of the five approaches which are:

- (1a) Traditional dynamic programming (full (n+1) x (W+1) table)
- (1b) Memory function dynamic programming (recursive 2D table that is cached)
- (1c) Space efficient dynamic programming (cached recursion with a hash table with separate chaining)
- (2a) Greedy approach using merge sort by value/weight ratio
- (2b) Greedy approach using a max heap built bottom up


## Running Web App

```
python flight_movies/server.py
```

## AI Use:
- PDF attached for review, mainly covering conceptual concepts as well as some trouble shooting and brainstorming
- AI was used to help us build the graph/chart
- AI was also used to help trouble shoot the bit hash
- AI was used to make the web app - https://chatgpt.com/s/cx_6b1a4a8c0dcc8191be3194c36f12f957


