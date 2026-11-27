import { createContext, useContext, useState, useCallback } from 'react'
import { api, SESSION_ID } from '../api'

const AppContext = createContext(null)

export function AppProvider({ children }) {
  const [scenario, setScenario] = useState('Normal')
  const [horizonDays, setHorizonDays] = useState(14)
  const [timeLimit, setTimeLimit] = useState(25)
  const [problem, setProblem] = useState(null)
  const [schedule, setSchedule] = useState(null)
  const [metrics, setMetrics] = useState(null)
  const [solverResult, setSolverResult] = useState(null)
  const [repairedSchedule, setRepairedSchedule] = useState(null)
  const [repairMetrics, setRepairMetrics] = useState(null)
  const [repairMeta, setRepairMeta] = useState(null)
  const [changedMask, setChangedMask] = useState(null)
  const [rebuildMeta, setRebuildMeta] = useState(null)
  const [benchmarkResults, setBenchmarkResults] = useState(null)
  const [loading, setLoading] = useState({})
  const [errors, setErrors] = useState({})
  const [config, setConfig] = useState(null)

  const setLoad = useCallback((key, val) => setLoading(p => ({ ...p, [key]: val })), [])
  const setErr = useCallback((key, val) => setErrors(p => ({ ...p, [key]: val })), [])

  const loadConfig = useCallback(async () => {
    try {
      const r = await api.getConfig()
      setConfig(r.data)
    } catch {}
  }, [])

  const loadProblem = useCallback(async (sc = scenario, hd = horizonDays) => {
    setLoad('problem', true)
    setErr('problem', null)
    try {
      const r = await api.loadProblem(SESSION_ID, sc, hd)
      if (r.data.success) {
        setProblem(r.data.problem)
        setSchedule(null)
        setMetrics(null)
        setSolverResult(null)
        setRepairedSchedule(null)
        setRepairMetrics(null)
        setRepairMeta(null)
        setChangedMask(null)
        setRebuildMeta(null)
      } else {
        setErr('problem', r.data.error)
      }
    } catch (e) {
      setErr('problem', e?.response?.data?.error || e.message)
    } finally {
      setLoad('problem', false)
    }
  }, [scenario, horizonDays, setLoad, setErr])

  const solve = useCallback(async () => {
    setLoad('solve', true)
    setErr('solve', null)
    try {
      const r = await api.solve(SESSION_ID, timeLimit)
      if (r.data.success && r.data.is_feasible) {
        setSchedule(r.data.schedule)
        setMetrics(r.data.metrics)
        setSolverResult(r.data)
        setRepairedSchedule(null)
        setRepairMetrics(null)
        setRepairMeta(null)
        setChangedMask(null)
        setRebuildMeta(null)
      } else if (r.data.success && !r.data.is_feasible) {
        setErr('solve', `Solver returned: ${r.data.status}. No feasible schedule.`)
      } else {
        setErr('solve', r.data.error)
      }
    } catch (e) {
      setErr('solve', e?.response?.data?.error || e.message)
    } finally {
      setLoad('solve', false)
    }
  }, [timeLimit, setLoad, setErr])

  const repair = useCallback(async (params) => {
    setLoad('repair', true)
    setErr('repair', null)
    try {
      const r = await api.repair(SESSION_ID, params)
      if (r.data.success) {
        setRepairedSchedule(r.data.repaired_schedule)
        setRepairMetrics(r.data.repair_metrics)
        setRepairMeta(r.data.repair_meta)
        setChangedMask(r.data.changed_mask)
        setRebuildMeta(r.data.rebuild_meta || null)
      } else {
        setErr('repair', r.data.error)
      }
    } catch (e) {
      setErr('repair', e?.response?.data?.error || e.message)
    } finally {
      setLoad('repair', false)
    }
  }, [setLoad, setErr])

  const runBenchmark = useCallback(async () => {
    setLoad('benchmark', true)
    setErr('benchmark', null)
    try {
      const r = await api.benchmark(horizonDays, 15)
      if (r.data.success) {
        setBenchmarkResults(r.data.results)
      } else {
        setErr('benchmark', r.data.error)
      }
    } catch (e) {
      setErr('benchmark', e?.response?.data?.error || e.message)
    } finally {
      setLoad('benchmark', false)
    }
  }, [horizonDays, setLoad, setErr])

  return (
    <AppContext.Provider value={{
      scenario, setScenario,
      horizonDays, setHorizonDays,
      timeLimit, setTimeLimit,
      problem, schedule, metrics, solverResult,
      repairedSchedule, repairMetrics, repairMeta, changedMask, rebuildMeta,
      benchmarkResults,
      loading, errors, config,
      loadProblem, solve, repair, runBenchmark, loadConfig,
    }}>
      {children}
    </AppContext.Provider>
  )
}

export const useApp = () => useContext(AppContext)
