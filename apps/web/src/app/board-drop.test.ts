import { expect, it } from "vitest";
import { peopleAfterDrop } from "./board-drop.ts";

it.each([
  ["replaces the first person only", ["alice", "bob"], "carol", ["carol", "bob"]],
  ["does not repeat a person already there", ["alice", "bob"], "bob", ["bob"]],
  ["sets the person of a row without anyone", undefined, "alice", ["alice"]],
  ["empties the value in the column without anyone", ["alice", "bob"], "", undefined],
])("%s", (_name, value, person, expected) => {
  expect(peopleAfterDrop(value, person)).toEqual(expected);
});
