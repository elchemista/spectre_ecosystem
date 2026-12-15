# Hex can unlock a package's children when a path checkout replaces its Hex
# release. Remove only the path entries from a temporary copy of the lock so
# the remaining packages must still resolve to their recorded versions.
Mix.start()

lockfile = Path.expand("_build/paths-#{System.pid()}.lock")
File.mkdir_p!(Path.dirname(lockfile))

try do
  Mix.Project.in_project(:integration, ".", [lockfile: lockfile], fn _ ->
    paths = for {app, Mix.SCM.Path} <- Mix.Project.deps_scms(), do: app
    Mix.Dep.Lock.read("mix.lock") |> Map.drop(paths) |> Mix.Dep.Lock.write()
    Mix.Task.run("deps.get", ["--check-locked"])
  end)
after
  File.rm(lockfile)
end
