// What an offer does to a team's payroll in its first season, and which teams could pay it. Free of the DOM so it can
// be tested. Salaries are in $M.

export type Payroll = {
  /** Players under contract or option, and their pay. */
  signed: number;
  pay_M: number;
  /** How many of them have an option on that season, and their pay. */
  options: number;
  options_M: number;
  /** Still owed to players the team waived or bought out. */
  waived_M: number;
};
export type Lines = Record<
  'cap' | 'tax' | 'first_apron' | 'second_apron' | 'mid_level' | 'minimum' | 'rookie_minimum',
  number
>;

/** The fewest standard contracts a team can carry, and the fewest players it's charged for under the cap. */
const ROSTER = 14;
const CHARGED = 12;

/** A team's payroll before it signs him, without what it's already due to pay him. */
export const without = (team: Payroll, his: number | null): Payroll =>
  his == null ? team : { ...team, signed: team.signed - 1, pay_M: team.pay_M - his };

/** The payroll with him at this salary, and minimum players until the roster is legal. */
export function withHim(team: Payroll, salary: number, lines: Lines) {
  const fill = Math.max(0, ROSTER - team.signed - 1);
  const total = team.pay_M + team.waived_M + salary + fill * lines.minimum;
  return { fill, fill_M: fill * lines.minimum, total };
}

/** The most he can start at with the payroll still under a line, to a tenth of a million. */
export const mostUnder = (team: Payroll, line: number, lines: Lines) =>
  Math.floor(10 * (line - withHim(team, 0, lines).total)) / 10;

/** The most a team could pay him with cap room if it lets its own free agents go. The league charges a team under the
 * cap a rookie minimum for each player it's short of 12. */
export const room = (team: Payroll, lines: Lines) =>
  lines.cap - team.pay_M - team.waived_M - Math.max(0, CHARGED - team.signed - 1) * lines.rookie_minimum;

/** The same if every option on its books is turned down. */
export const mostRoom = (team: Payroll, lines: Lines) =>
  room({ ...team, signed: team.signed - team.options, pay_M: team.pay_M - team.options_M }, lines);

/** Teams with the cap room for this salary, those that would have it if every option were turned down, and how many of
 * the rest could use the mid-level exception without going over the first apron. */
export function whoCouldPay(teams: Record<string, Payroll>, salary: number, lines: Lines) {
  const all = Object.entries(teams)
    .map(([team, payroll]) => ({ team, payroll, room: room(payroll, lines), most: mostRoom(payroll, lines) }))
    .sort((a, b) => b.room - a.room);
  const midLevel = all.filter(
    (t) => t.most < salary && salary <= lines.mid_level && withHim(t.payroll, salary, lines).total <= lines.first_apron,
  );
  return {
    under: all.filter((t) => t.room >= salary),
    maybe: all.filter((t) => t.room < salary && t.most >= salary),
    midLevel: midLevel.length,
  };
}
