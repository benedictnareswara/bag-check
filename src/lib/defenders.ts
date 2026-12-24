import { fold } from './fold';

// The NBA's All-Defensive Teams, voted by media. Newest first.
const TEAMS = [
  {
    season: '2025-26',
    source: 'https://www.hoopsrumors.com/2026/05/nba-announces-2025-26-all-defensive-teams.html',
    players: [
      'Victor Wembanyama',
      'Chet Holmgren',
      'Ausar Thompson',
      'Rudy Gobert',
      'Derrick White',
      'Scottie Barnes',
      'Cason Wallace',
      'Bam Adebayo',
      'OG Anunoby',
      'Dyson Daniels',
    ],
  },
  {
    season: '2024-25',
    source: 'https://www.nba.com/news/2024-25-all-defensive-teams-announced',
    players: [
      'Dyson Daniels',
      'Luguentz Dort',
      'Draymond Green',
      'Evan Mobley',
      'Amen Thompson',
      'Toumani Camara',
      'Rudy Gobert',
      'Jaren Jackson Jr.',
      'Jalen Williams',
      'Ivica Zubac',
    ],
  },
];

/** The latest of the last two All-Defensive Teams he made, if any. */
export const allDefense = (player: string) => TEAMS.find((t) => t.players.some((p) => fold(p) === fold(player)));
