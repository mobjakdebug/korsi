mod applications;
mod displays;
mod library;
mod niri;
mod performance;
mod profile;
mod recent;
mod storage;
mod store;

use std::{env, io, process::ExitCode};
use store::Store;

type Result<T> = std::result::Result<T, Box<dyn std::error::Error>>;

fn run() -> Result<()> {
    let args: Vec<_> = env::args().skip(1).collect();
    let words: Vec<_> = args.iter().map(String::as_str).collect();
    match words.as_slice() {
        ["info"] => profile::show(&Store::user()?.export()?),
        ["performance", "watch"] => performance::watch()?,
        ["niri", "watch"] => niri::watch()?,
        ["niri", "displays"] => println!("{}", displays::list()?),
        ["niri", "try-scale", name, before, percent] => displays::preview(name, before, percent)?,
        ["niri", "guard-scale", name, before, percent] => displays::guard(name, before, percent)?,
        ["niri", "style", data] => niri::style(&profile::decode(data.as_bytes())?)?,
        ["niri", action @ ..] => niri::action(action)?,
        ["apps", "list"] => println!("{}", applications::list()),
        ["storage", args @ ..] => println!("{}", storage::run(args)?),
        ["apps", "launch", id] => applications::launch(id)?,
        ["apps", "pins"] => println!("{}", Store::dock()?.pins()?),
        ["apps", "restore-pins"] => Store::dock()?.restore_pins()?,
        ["apps", "pin" | "unpin", id] => {
            println!("{}", Store::dock()?.pin(id, words[1] == "pin")?)
        }
        ["recent", "list"] => println!("{}", recent::list()?),
        ["recent", "open", path] => recent::open(path)?,
        ["profile", "list"] => {
            for layout in profile::catalog()["layouts"].as_array().unwrap() {
                println!("{}", layout["id"].as_str().unwrap());
            }
            for name in Store::library()?.names()? {
                println!("{name}");
            }
        }
        ["profile", "defaults"] => println!("{}", profile::catalog()["defaults"]),
        ["profile", "export"] => println!("{}", Store::user()?.export()?),
        ["profile", "export", name] => println!("{}", Store::library()?.named(name)?),
        ["profile", "copy", name] => Store::library()?.edit_library(&[
            "copy",
            name,
            &Store::user()?.export()?.to_string(),
        ])?,
        ["profile", "rename", old, new] => Store::library()?.edit_library(&["rename", old, new])?,
        ["profile", "remove", name] => Store::library()?.edit_library(&["remove", name])?,
        ["profile", "restore-copies"] => Store::library()?.edit_library(&["restore"])?,
        ["profile", "inspect"] => {
            let mut state = Store::user()?.inspect();
            state["library"] = Store::library()?.library_state();
            println!("{state}");
        }
        ["profile", "edit-library", revision, action @ ..] => {
            println!("{}", Store::library()?.edit_current(revision, action)?);
        }
        ["profile", "repair", backup] => {
            println!(
                "{}",
                Store::user()?.repair(&profile::decode(backup.as_bytes())?)?
            );
        }
        ["profile", "read-file", path] => {
            println!("{}", profile::read(&profile::transfer_path(path)?)?)
        }
        ["profile", "write-file", path, data] => profile::write_new(
            &profile::transfer_path(path)?,
            &profile::decode(data.as_bytes())?,
        )?,
        [
            "profile",
            operation @ ("commit" | "commit-session"),
            data,
            base,
        ] => {
            let draft = profile::decode(data.as_bytes())?;
            let expected = profile::decode(base.as_bytes())?;
            if *operation == "commit-session" {
                niri::style(&draft)?;
            }
            println!("{}", Store::user()?.commit_draft(&draft, &expected)?);
        }
        ["profile", "validate"] => {
            profile::decode(io::stdin().lock())?;
        }
        ["profile", "import"] => Store::user()?.save(&profile::decode(io::stdin().lock())?)?,
        ["profile", "save", json] => Store::user()?.save(&profile::decode(json.as_bytes())?)?,
        ["profile", "restore"] => Store::user()?.restore()?,
        ["profile", "apply", name] => Store::user()?.apply(name)?,
        ["doctor"] => Store::doctor()?,
        ["--version"] => println!("korsi-core {}", env!("CARGO_PKG_VERSION")),
        _ => {
            return Err(
                "usage: korsi info | profile list|export|validate|import|restore|apply NAME|copy NAME|rename OLD NEW|remove NAME|restore-copies | apps list|pins|restore-pins | storage scan".into(),
            );
        }
    }
    Ok(())
}

fn main() -> ExitCode {
    match run() {
        Ok(()) => ExitCode::SUCCESS,
        Err(e) => {
            eprintln!("korsi: {e}");
            ExitCode::FAILURE
        }
    }
}
