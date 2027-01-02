import { AnimatePresence, motion } from 'framer-motion';
import { useState } from 'react';
import { Navbar } from './components/Navbar';
import { DEFAULT_CONFIG } from './lib/constants';
import type { HistoryEntry, PuzzleConfig, ViewId } from './lib/types';
import { CompareView } from './views/CompareView';
import { OverviewView } from './views/OverviewView';
import { PlayView } from './views/PlayView';
import { RulesView } from './views/RulesView';
import { VisualizerView } from './views/VisualizerView';

export default function App() {
  const [activeView, setActiveView] = useState<ViewId>('overview');
  const [config, setConfig] = useState<PuzzleConfig>(DEFAULT_CONFIG);
  const [pendingHistory, setPendingHistory] = useState<HistoryEntry[] | null>(null);

  const handleNavigate = (view: ViewId) => {
    setActiveView(view);
    window.scrollTo({ top: 0, behavior: 'smooth' });
  };

  const handleInspectHistory = (target: ViewId, history: HistoryEntry[]) => {
    setPendingHistory(history);
    handleNavigate(target);
  };

  return (
    <div className="min-h-screen flex flex-col bg-[#090D16] text-slate-100">
      <Navbar activeView={activeView} onNavigate={handleNavigate} />

      <main className="flex-1">
        <AnimatePresence mode="wait">
          <motion.div
            key={activeView}
            initial={{ opacity: 0, y: 6 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -4 }}
            transition={{ duration: 0.16, ease: [0.16, 1, 0.3, 1] }}
          >
            {activeView === 'overview' && (
              <OverviewView config={config} onNavigate={handleNavigate} />
            )}
            {activeView === 'rules' && (
              <RulesView
                config={config}
                onConfigChange={setConfig}
                onNavigate={handleNavigate}
              />
            )}
            {activeView === 'backtracking' && (
              <VisualizerView
                algorithm="backtracking"
                config={config}
                initialHistory={pendingHistory}
                onConsumeInitialHistory={() => setPendingHistory(null)}
                onNavigate={handleNavigate}
              />
            )}
            {activeView === 'branch_bound' && (
              <VisualizerView
                algorithm="branch_bound"
                config={config}
                initialHistory={pendingHistory}
                onConsumeInitialHistory={() => setPendingHistory(null)}
                onNavigate={handleNavigate}
              />
            )}
            {activeView === 'compare' && (
              <CompareView config={config} onInspectHistory={handleInspectHistory} />
            )}
            {activeView === 'play' && (
              <PlayView config={config} onInspectHistory={handleInspectHistory} />
            )}
          </motion.div>
        </AnimatePresence>
      </main>

      <footer className="border-t border-[#1E2A42] bg-[#080B13] mt-16">
        <div className="mx-auto max-w-[1440px] px-4 sm:px-6 lg:px-8 py-6 flex flex-wrap items-center justify-between gap-4 text-xs text-slate-500">
          <span>
            GUESS: Inside the Algorithm · Case Study based on Simon Tatham’s Guess puzzle · MIT License © 2026 Immadi Vanshika
          </span>
          <div className="flex items-center gap-4">
            <a
              href="https://github.com/INSVanshu/Guess_Case-Study"
              target="_blank"
              rel="noreferrer"
              className="hover:text-slate-300 transition-colors"
            >
              Source Repository
            </a>
            <a
              href="https://www.chiark.greenend.org.uk/~sgtatham/puzzles/js/guess.html"
              target="_blank"
              rel="noreferrer"
              className="hover:text-slate-300 transition-colors"
            >
              Original Puzzle
            </a>
          </div>
        </div>
      </footer>
    </div>
  );
}
