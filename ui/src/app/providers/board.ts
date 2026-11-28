import { create } from "zustand";
import type { MountedBoard } from "../../engine/views/area/board";
import { type BoardCommands, type BoardView, EMPTY_VIEW } from "../../engine/views/area/view";

// The bridge between the drawing engine and React: the engine writes one `BoardView` into its own store, this zustand store
// mirrors it so any component can select the part it draws, and `commands` is the only way back. React never sets the hat,
// the lens, the selection or the camera itself.

interface BoardState {
  readonly view: BoardView;
  readonly commands: BoardCommands | null;
  /** Mirror a mounted board; the returned function lets go of it. */
  attach(board: MountedBoard): () => void;
}

export const useBoard = create<BoardState>((set) => ({
  view: EMPTY_VIEW,
  commands: null,
  attach(board) {
    set({ view: board.view.get(), commands: board.commands });
    const stop = board.view.subscribe(() => set({ view: board.view.get() }));
    return () => {
      stop();
      set({ view: EMPTY_VIEW, commands: null });
    };
  },
}));
