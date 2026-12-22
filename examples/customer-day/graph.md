# Relationship graph (nodes = people, edges = interactions)

```mermaid
graph LR
  arun[Arun Kumar]
  daniel[Daniel Lim]
  farid[Farid Hassan]
  jessica[Jessica Ong]
  mei[Mei Ling Tan]
  nurul[Nurul Izzah]
  siti[Siti Aminah]
  wei[Wei Jie Tan]
  mei -->|reply:4 mention:3| siti
  mei -->|reply:2 mention:2| daniel
  nurul -->|reply:4| mei
  mei -->|reply:3 mention:1| jessica
  mei -->|reply:2 mention:2| arun
  daniel -->|reply:1 mention:2| mei
  siti -->|reply:3| wei
  wei -->|reply:2 mention:1| arun
  jessica -->|reply:3| arun
  siti -->|reply:3| mei
  jessica -->|reply:1 mention:2| wei
```

| From → To | replies | patches | mentions | validations |
|---|---|---|---|---|
| Mei Ling Tan → Siti Aminah | 4 | 0 | 3 | 0 |
| Mei Ling Tan → Daniel Lim | 2 | 0 | 2 | 0 |
| Nurul Izzah → Mei Ling Tan | 4 | 0 | 0 | 0 |
| Mei Ling Tan → Jessica Ong | 3 | 0 | 1 | 0 |
| Mei Ling Tan → Arun Kumar | 2 | 0 | 2 | 0 |
| Daniel Lim → Mei Ling Tan | 1 | 0 | 2 | 0 |
| Siti Aminah → Wei Jie Tan | 3 | 0 | 0 | 0 |
| Wei Jie Tan → Arun Kumar | 2 | 0 | 1 | 0 |
| Jessica Ong → Arun Kumar | 3 | 0 | 0 | 0 |
| Siti Aminah → Mei Ling Tan | 3 | 0 | 0 | 0 |
| Jessica Ong → Wei Jie Tan | 1 | 0 | 2 | 0 |
| Arun Kumar → Farid Hassan | 2 | 0 | 0 | 0 |
| Daniel Lim → Nurul Izzah | 2 | 0 | 0 | 0 |
| Jessica Ong → Siti Aminah | 1 | 0 | 1 | 0 |
| Siti Aminah → Jessica Ong | 0 | 0 | 2 | 0 |
| Arun Kumar → Wei Jie Tan | 2 | 0 | 0 | 0 |
| Wei Jie Tan → Siti Aminah | 2 | 0 | 0 | 0 |
| Siti Aminah → Nurul Izzah | 1 | 0 | 1 | 0 |
| Nurul Izzah → Jessica Ong | 1 | 0 | 1 | 0 |
| Jessica Ong → Daniel Lim | 1 | 0 | 1 | 0 |
| Mei Ling Tan → Farid Hassan | 1 | 0 | 1 | 0 |
| Farid Hassan → Nurul Izzah | 1 | 0 | 1 | 0 |
