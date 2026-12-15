defmodule Spectre.Ecosystem.LockedDepsTest do
  use ExUnit.Case, async: true

  @helper Path.expand("../scripts/locked_deps.exs", __DIR__)

  @tag :tmp_dir
  test "a path override keeps its transitive dependency locked without editing mix.lock", %{
    tmp_dir: dir
  } do
    child = Path.join(dir, "child")
    project(child, :child, [])
    project(Path.join(dir, "parent"), :parent, child: [git: child])
    project(dir, :fixture, parent: [path: "parent"])

    git = fn args ->
      {output, 0} = System.cmd("git", args, cd: child, stderr_to_stdout: true)
      String.trim(output)
    end

    git.(~w(init -q -b main))
    git.(~w(add mix.exs))
    git.(~w(-c user.name=Fixture -c user.email=test@example.test commit -q -m fixture))
    revision = git.(~w(rev-parse HEAD))
    lockfile = Path.join(dir, "mix.lock")
    parent = {:git, "unused", revision, []}

    fetch = fn lock ->
      contents = inspect(lock)
      File.write!(lockfile, contents)

      result =
        System.cmd("elixir", [@helper],
          cd: dir,
          env: [{"HEX_OFFLINE", "1"}],
          stderr_to_stdout: true
        )

      assert File.read!(lockfile) == contents
      assert Path.wildcard(Path.join(dir, "_build/paths-*.lock")) == []
      result
    end

    assert {_, 0} = fetch.(%{parent: parent, child: {:git, child, revision, []}})
    assert {error, 1} = fetch.(%{parent: parent})
    assert error =~ "--check-locked"
  end

  defp project(dir, app, deps) do
    File.mkdir_p!(dir)

    File.write!(Path.join(dir, "mix.exs"), """
    defmodule #{Macro.camelize(to_string(app))}.MixProject do
      use Mix.Project
      def project, do: [app: #{inspect(app)}, version: "0.1.0", deps: #{inspect(deps)}]
    end
    """)
  end
end
