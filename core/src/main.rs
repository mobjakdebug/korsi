mod applications;
mod niri;
mod profile;
mod recent;
mod store;

use std::{env, io, process::ExitCode};
use store::Store;

type Result<T> = std::result::Result<T, Box<dyn std::error::Error>>;

fn run() -> Result<()> {
    let args: Vec<_> = env::args().skip(1).collect();
    let words: Vec<_> = args.iter().map(String::as_str).collect();
    match words.as_slice() {
        ["info"] => profile::show(&Store::user()?.export()?),
        ["niri", "watch"] => niri::watch()?,
        ["niri", "style", data] => niri::style(&profile::decode(data.as_bytes())?)?,
        ["niri", action @ ..] => niri::action(action)?,
        ["apps", "list"] => println!("{}", applications::list()),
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
        }
        ["profile", "export"] => println!("{}", Store::user()?.export()?),
        ["profile", "validate"] => {
            profile::decode(io::stdin().lock())?;
        }
        ["profile", "import"] => Store::user()?.save(&profile::decode(io::stdin().lock())?)?,
        ["profile", "save", json] => Store::user()?.save(&profile::decode(json.as_bytes())?)?,
        ["profile", "restore"] => Store::user()?.restore()?,
        ["profile", "apply", name] => Store::user()?.apply(name)?,
        ["doctor"] => {
            let store = Store::user()?;
            let profile = store.export()?;
            profile::validate(&profile)?;
            println!("Desktop profile: valid (schema {})", profile["version"]);
            println!("Config directory: {}", store.0.display());
        }
        ["--version"] => println!("korsi-core {}", env!("CARGO_PKG_VERSION")),
        _ => {
            return Err(
                "usage: korsi info | profile list|export|validate|import|restore|apply NAME | apps list|pins|restore-pins".into(),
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
